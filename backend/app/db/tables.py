"""Tables for caching, audit logging, human review and evals.
Mirrors db/schema.sql (for running directly in the Supabase SQL editor)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SnapshotCache(Base):
    __tablename__ = "snapshot_cache"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)  # "<TICKER>:<mode>"
    payload: Mapped[dict] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(12), index=True)
    lens: Mapped[str] = mapped_column(String(16))
    mode: Mapped[str] = mapped_column(String(12))
    retrieval_backend: Mapped[str] = mapped_column(String(20))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class MetricResult(Base):
    __tablename__ = "metric_result"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audit_log.id"), index=True)
    ticker: Mapped[str] = mapped_column(String(12))
    lens: Mapped[str] = mapped_column(String(16))
    metric_key: Mapped[str] = mapped_column(String(40))
    value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    display: Mapped[str] = mapped_column(String(80))
    formula: Mapped[str] = mapped_column(String(200))
    period: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(80))
    inputs: Mapped[dict] = mapped_column(JSON)


class RetrievalLog(Base):
    __tablename__ = "retrieval_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audit_log.id"), index=True)
    lens: Mapped[str] = mapped_column(String(16))
    metric_key: Mapped[str] = mapped_column(String(40))
    query: Mapped[str] = mapped_column(Text)
    chunk_ids: Mapped[list] = mapped_column(JSON)
    similarities: Mapped[list] = mapped_column(JSON)
    backend: Mapped[str] = mapped_column(String(20))


class ReviewItem(Base):
    __tablename__ = "review_item"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audit_log.id"), index=True)
    metric_result_id: Mapped[int] = mapped_column(ForeignKey("metric_result.id"))
    retrieval_log_id: Mapped[Optional[int]] = mapped_column(ForeignKey("retrieval_log.id"), nullable=True)
    reason: Mapped[str] = mapped_column(String(80))  # "sampled", "data gap", "flagged by visitor: ..."
    state: Mapped[str] = mapped_column(String(12), default="pending", index=True)  # pending | done
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class HumanReview(Base):
    __tablename__ = "human_review"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_item_id: Mapped[int] = mapped_column(ForeignKey("review_item.id"), index=True)
    reviewer: Mapped[str] = mapped_column(String(80))
    math_check: Mapped[str] = mapped_column(String(20))
    filing_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    retrieval_checks: Mapped[dict] = mapped_column(JSON)
    wording_check: Mapped[str] = mapped_column(String(20))
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class GoldenCase(Base):
    """Eval cases. kind='math': a reviewer-confirmed metric value. kind='retrieval': query → relevant chunk ids."""
    __tablename__ = "golden_case"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(12), index=True)
    payload: Mapped[dict] = mapped_column(JSON)
    origin: Mapped[str] = mapped_column(String(40))  # "seed" | "human_review:<id>"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class EvalRun(Base):
    __tablename__ = "eval_run"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    commit_sha: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    math_correct: Mapped[int] = mapped_column(Integer)
    math_total: Mapped[int] = mapped_column(Integer)
    retrieval_hits: Mapped[int] = mapped_column(Integer)
    retrieval_total: Mapped[int] = mapped_column(Integer)
    compliance_hits: Mapped[int] = mapped_column(Integer)
    human_agreement: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reviewed_count: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
