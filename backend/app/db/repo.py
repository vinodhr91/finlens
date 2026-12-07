"""Persistence helpers: cache, audit logging, review queue, golden cases, eval runs."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import AuditResponse, FinancialSnapshot, ReviewSubmission
from .tables import AuditLog, EvalRun, GoldenCase, HumanReview, MetricResult, RetrievalLog, ReviewItem, SnapshotCache


# ---------- cache ----------

def cache_get(db: Session, ticker: str, mode: str) -> Optional[FinancialSnapshot]:
    row = db.get(SnapshotCache, f"{ticker}:{mode}")
    if row is None:
        return None
    fetched = row.fetched_at if row.fetched_at.tzinfo else row.fetched_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) - fetched > timedelta(seconds=settings.cache_ttl_seconds):
        return None
    return FinancialSnapshot.model_validate(row.payload)


def cache_put(db: Session, snap: FinancialSnapshot) -> None:
    db.merge(SnapshotCache(key=f"{snap.ticker}:{snap.mode}", payload=snap.model_dump(mode="json"),
                           fetched_at=datetime.now(timezone.utc)))
    db.commit()


# ---------- audit log + review sampling ----------

def log_audit(db: Session, resp: AuditResponse, retrievals: list[dict], rng: random.Random | None = None) -> int:
    rng = rng or random
    audit = AuditLog(ticker=resp.header.ticker, lens=resp.lens, mode=resp.header.mode,
                     retrieval_backend=resp.retrieval_backend, response=resp.model_dump(mode="json"))
    db.add(audit)
    db.flush()
    metric_rows: list[MetricResult] = []
    for card in resp.cards:
        for row in card.rows:
            r = row.reported
            mr = MetricResult(audit_id=audit.id, ticker=resp.header.ticker, lens=card.lens, metric_key=row.key,
                              value=r.value, display=r.display, formula=r.formula, period=r.period, source=r.source,
                              inputs=r.inputs)
            db.add(mr)
            metric_rows.append(mr)
    db.flush()
    logs: dict[tuple[str, str], RetrievalLog] = {}
    for ret in retrievals:
        rl = RetrievalLog(audit_id=audit.id, backend=resp.retrieval_backend, **ret)
        db.add(rl)
        logs[(ret["lens"], ret["metric_key"])] = rl
    db.flush()
    # Data gaps always go to review; otherwise sample one metric at the configured rate.
    for mr in metric_rows:
        if "of 10 FY available" in mr.period or "of 5 FY available" in mr.period:
            _enqueue(db, audit.id, mr, logs.get((mr.lens, mr.metric_key)), "Data gap")
            break
    if metric_rows and rng.random() < settings.review_sample_rate:
        mr = rng.choice(metric_rows)
        _enqueue(db, audit.id, mr, logs.get((mr.lens, mr.metric_key)), "Sampled for audit")
    db.commit()
    return audit.id


def _enqueue(db: Session, audit_id: int, mr: MetricResult, rl: Optional[RetrievalLog], reason: str) -> None:
    db.add(ReviewItem(audit_id=audit_id, metric_result_id=mr.id, retrieval_log_id=rl.id if rl else None, reason=reason))


def flag_metric(db: Session, audit_id: int, metric_key: str, note: Optional[str]) -> Optional[int]:
    mr = db.scalars(select(MetricResult).where(MetricResult.audit_id == audit_id, MetricResult.metric_key == metric_key)).first()
    if mr is None:
        return None
    rl = db.scalars(select(RetrievalLog).where(RetrievalLog.audit_id == audit_id, RetrievalLog.metric_key == metric_key)).first()
    item = ReviewItem(audit_id=audit_id, metric_result_id=mr.id, retrieval_log_id=rl.id if rl else None,
                      reason=("Flagged by visitor: " + note)[:80] if note else "Flagged by visitor")
    db.add(item)
    db.commit()
    return item.id


# ---------- review queue ----------

def review_queue(db: Session, limit: int = 50) -> list[dict]:
    from .. import frameworks
    from ..rag.corpus import load_chunks

    chunks = {c.id: c for c in load_chunks()}
    items = db.scalars(select(ReviewItem).where(ReviewItem.state == "pending").order_by(ReviewItem.id).limit(limit)).all()
    out = []
    for it in items:
        mr = db.get(MetricResult, it.metric_result_id)
        rl = db.get(RetrievalLog, it.retrieval_log_id) if it.retrieval_log_id else None
        spec = frameworks.LENSES[mr.lens]
        row = next(r for r in spec.rows if r.key == mr.metric_key)
        out.append({
            "id": it.id, "reason": it.reason, "ticker": mr.ticker, "lens": mr.lens, "lens_title": spec.title,
            "metric_key": mr.metric_key, "metric_name": row.name, "display": mr.display, "value": mr.value,
            "formula": mr.formula, "period": mr.period, "source": mr.source, "inputs": mr.inputs, "baseline": row.baseline,
            "query": rl.query if rl else row.query,
            "hits": [{"chunk_id": cid, "similarity": sim, "text": chunks[cid].display_text if cid in chunks else ""}
                     for cid, sim in zip(rl.chunk_ids, rl.similarities)] if rl else [],
        })
    return out


def pending_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(ReviewItem).where(ReviewItem.state == "pending")) or 0


def submit_review(db: Session, sub: ReviewSubmission) -> int:
    item = db.get(ReviewItem, sub.review_item_id)
    if item is None or item.state != "pending":
        raise LookupError("Review item not found or already reviewed")
    hr = HumanReview(review_item_id=item.id, reviewer=sub.reviewer, math_check=sub.math_check, filing_value=sub.filing_value,
                     retrieval_checks=sub.retrieval_checks, wording_check=sub.wording_check, notes=sub.notes)
    db.add(hr)
    item.state = "done"
    db.flush()
    mr = db.get(MetricResult, item.metric_result_id)
    rl = db.get(RetrievalLog, item.retrieval_log_id) if item.retrieval_log_id else None
    origin = f"human_review:{hr.id}"
    if sub.math_check == "matches_filing" and mr.value is not None:
        db.add(GoldenCase(kind="math", origin=origin, payload={
            "ticker": mr.ticker, "metric_key": mr.metric_key, "formula": mr.formula, "inputs": mr.inputs,
            "expected": mr.value, "period": mr.period}))
    elif sub.math_check == "does_not_match" and sub.filing_value is not None:
        db.add(GoldenCase(kind="math", origin=origin, payload={
            "ticker": mr.ticker, "metric_key": mr.metric_key, "formula": mr.formula, "inputs": mr.inputs,
            "expected": sub.filing_value, "period": mr.period, "app_value": mr.value}))
    relevant = [cid for cid, v in sub.retrieval_checks.items() if v == "relevant"]
    if rl and relevant:
        db.add(GoldenCase(kind="retrieval", origin=origin, payload={
            "lens": rl.lens, "metric_key": rl.metric_key, "query": rl.query, "relevant_chunks": relevant}))
    db.commit()
    return hr.id


def human_agreement(db: Session) -> tuple[Optional[float], int]:
    reviews = db.scalars(select(HumanReview)).all()
    if not reviews:
        return None, 0
    ok = sum(1 for r in reviews if r.math_check == "matches_filing" and r.wording_check == "neutral"
             and all(v != "not_relevant" for v in r.retrieval_checks.values()))
    return ok / len(reviews), len(reviews)


def golden_cases(db: Session, kind: str) -> list[dict]:
    return [g.payload for g in db.scalars(select(GoldenCase).where(GoldenCase.kind == kind)).all()]


def save_eval_run(db: Session, **kw) -> int:
    run = EvalRun(**kw)
    db.add(run)
    db.commit()
    return run.id


def eval_runs(db: Session, limit: int = 20) -> list[dict]:
    runs = db.scalars(select(EvalRun).order_by(EvalRun.id.desc()).limit(limit)).all()
    return [{"id": r.id, "commit_sha": r.commit_sha, "created_at": r.created_at.isoformat(),
             "math_correct": r.math_correct, "math_total": r.math_total, "retrieval_hits": r.retrieval_hits,
             "retrieval_total": r.retrieval_total, "compliance_hits": r.compliance_hits,
             "human_agreement": r.human_agreement, "reviewed_count": r.reviewed_count, "details": r.details} for r in runs]
