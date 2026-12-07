"""FinLens API."""
from __future__ import annotations

import logging
import os
import re
from contextlib import asynccontextmanager
from typing import Iterator, Literal

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .audit import build_audit
from .compliance import ComplianceViolation, scan_payload
from .config import DISCLAIMER, settings
from .db import repo
from .db.database import SessionLocal, init_db
from .frameworks import LENS_LABELS
from .models import AuditResponse, FlagRequest, ReviewSubmission
from .providers.base import LiveProvider, SnapshotProvider
from .providers.market import MarketError
from .providers.sec_edgar import SecError
from .rag.retriever import get_retriever

log = logging.getLogger("finlens")
TICKER_RE = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")



@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="FinLens API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-FinLens-Token", "X-FinLens-Reviewer"])


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class SyntheticProvider:
    """FINLENS_PROVIDER=synthetic: offline demo with the fictional ticker SYNTH only."""

    def get(self, ticker: str, mode: str):
        from .providers.synthetic import snapshot
        if ticker != "SYNTH":
            raise SecError("Offline mode serves only the synthetic ticker SYNTH")
        return snapshot(mode)


def get_provider() -> SnapshotProvider:
    return SyntheticProvider() if os.getenv("FINLENS_PROVIDER") == "synthetic" else LiveProvider()


def require_access(x_finlens_token: str | None = Header(default=None)) -> None:
    if settings.access_token and x_finlens_token != settings.access_token:
        raise HTTPException(401, "Access token required")


def require_reviewer(x_finlens_reviewer: str | None = Header(default=None)) -> None:
    if settings.reviewer_token and x_finlens_reviewer != settings.reviewer_token:
        raise HTTPException(401, "Reviewer token required")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/meta")
def meta() -> dict:
    return {"disclaimer": DISCLAIMER, "lenses": LENS_LABELS, "demo_tickers": ["AAPL", "MSFT", "TSLA", "NVDA"],
            "access_required": bool(settings.access_token), "education_lag_days": settings.education_lag_days}


@app.get("/api/audit/{ticker}", response_model=AuditResponse, dependencies=[Depends(require_access)])
def audit(ticker: str, lens: Literal["all", "graham", "dorsey", "lynch", "mukherjea"] = "all",
          mode: Literal["live", "education"] = Query("live"), db: Session = Depends(get_db),
          provider: SnapshotProvider = Depends(get_provider)) -> AuditResponse:
    t = ticker.strip().upper()
    if not TICKER_RE.match(t):
        raise HTTPException(422, "Enter a US ticker such as AAPL")
    snap = repo.cache_get(db, t, mode)
    if snap is None:
        try:
            snap = provider.get(t, mode)
        except (SecError, MarketError) as exc:
            raise HTTPException(404, str(exc)) from exc
        except httpx.HTTPStatusError as exc:
            log.exception("data fetch failed")
            host = exc.request.url.host
            code = exc.response.status_code
            hint = " (SEC is refusing this server; check SEC_USER_AGENT or the host's IP)" if code in (403, 429) and "sec.gov" in host else ""
            raise HTTPException(502, f"Data source {host} answered HTTP {code}{hint}") from exc
        except Exception as exc:
            log.exception("data fetch failed")
            raise HTTPException(502, f"Market data source unavailable: {type(exc).__name__}: {str(exc)[:160]}") from exc
        if not snap.annual:
            raise HTTPException(404, f"No 10-K financial data found for {t}")
        repo.cache_put(db, snap)
    resp, retrievals = build_audit(snap, lens, get_retriever())
    violations = scan_payload(resp.model_dump(mode="json"))
    if violations:  # fail closed: never ship evaluative wording
        log.error("Compliance guard blocked response: %s", violations)
        raise HTTPException(500, "Compliance guard blocked this response")
    resp.audit_id = repo.log_audit(db, resp, retrievals)
    return resp


@app.post("/api/flag", dependencies=[Depends(require_access)])
def flag(req: FlagRequest, db: Session = Depends(get_db)) -> dict:
    item_id = repo.flag_metric(db, req.audit_id, req.metric_key, req.note)
    if item_id is None:
        raise HTTPException(404, "Metric not found for that audit")
    return {"review_item_id": item_id}


@app.get("/api/review/queue", dependencies=[Depends(require_reviewer)])
def review_queue(db: Session = Depends(get_db)) -> dict:
    return {"pending": repo.pending_count(db), "items": repo.review_queue(db)}


@app.post("/api/review", dependencies=[Depends(require_reviewer)])
def submit_review(sub: ReviewSubmission, db: Session = Depends(get_db)) -> dict:
    try:
        return {"human_review_id": repo.submit_review(db, sub)}
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/evals", dependencies=[Depends(require_reviewer)])
def evals(db: Session = Depends(get_db)) -> dict:
    agreement, reviewed = repo.human_agreement(db)
    return {"runs": repo.eval_runs(db), "human_agreement": agreement, "reviewed_count": reviewed,
            "pending_reviews": repo.pending_count(db)}


__all__ = ["app", "ComplianceViolation"]
