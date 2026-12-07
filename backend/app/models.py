"""API contracts.

Deliberately absent everywhere: score, rating, grade, status, verdict,
signal or recommendation fields. tests/test_compliance.py enforces this.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Mode = Literal["live", "education"]


class AnnualRecord(BaseModel):
    """One fiscal year of figures from the 10-K (USD unless noted)."""
    fiscal_year: int
    period_end: Optional[str] = None
    revenue: Optional[float] = None
    operating_income: Optional[float] = None
    net_income: Optional[float] = None
    eps_diluted: Optional[float] = None
    depreciation_amortization: Optional[float] = None
    operating_cash_flow: Optional[float] = None
    capex: Optional[float] = None
    total_assets: Optional[float] = None
    current_assets: Optional[float] = None
    current_liabilities: Optional[float] = None
    total_debt: Optional[float] = None
    total_equity: Optional[float] = None
    cash_and_short_term_investments: Optional[float] = None
    inventory: Optional[float] = None


class Quote(BaseModel):
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    exchange: Optional[str] = None
    price: Optional[float] = None
    price_date: Optional[str] = None
    shares_outstanding: Optional[float] = None
    eps_ttm: Optional[float] = None


class FinancialSnapshot(BaseModel):
    ticker: str
    quote: Quote
    annual: list[AnnualRecord] = Field(default_factory=list)  # newest first
    mode: Mode
    sources: dict[str, str] = Field(default_factory=dict)
    fetched_at: str


class MetricValue(BaseModel):
    value: Optional[float] = None
    display: str
    period: str
    source: str
    formula: str
    inputs: dict[str, Optional[float]] = Field(default_factory=dict)
    unavailable_reason: Optional[str] = None


class Excerpt(BaseModel):
    chunk_id: str
    text: str
    book: str
    label: str  # "Corpus note · summary of <book>"
    similarity: Optional[float] = None


class MetricRow(BaseModel):
    key: str
    name: str
    reported: MetricValue
    baseline: str
    excerpts: list[Excerpt] = Field(default_factory=list)


class FrameworkCard(BaseModel):
    lens: str
    title: str
    book: str
    rows: list[MetricRow]
    reference_list: list[str] = Field(default_factory=list)  # e.g. Dorsey's four moat sources


class StockHeader(BaseModel):
    ticker: str
    company_name: str
    sector: Optional[str]
    exchange: Optional[str]
    price: MetricValue
    market_cap: MetricValue
    pe: MetricValue
    mode: Mode
    fetched_at: str


class AuditResponse(BaseModel):
    audit_id: Optional[int] = None
    disclaimer: str
    lens: str
    header: StockHeader
    cards: list[FrameworkCard]
    retrieval_backend: str


class ReviewSubmission(BaseModel):
    review_item_id: int
    reviewer: str = Field(min_length=1, max_length=80)
    math_check: Literal["matches_filing", "does_not_match", "cannot_verify"]
    retrieval_checks: dict[str, Literal["relevant", "partly_relevant", "not_relevant"]] = Field(default_factory=dict)
    wording_check: Literal["neutral", "flag_wording"]
    filing_value: Optional[float] = None
    notes: Optional[str] = Field(default=None, max_length=2000)


class FlagRequest(BaseModel):
    audit_id: int
    metric_key: str
    note: Optional[str] = Field(default=None, max_length=500)
