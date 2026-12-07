"""Builds a FinancialSnapshot from the market quote + SEC filings, with a TTL cache in the DB."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from ..config import settings
from ..models import FinancialSnapshot, Mode
from . import market, sec_edgar


class SnapshotProvider(Protocol):
    def get(self, ticker: str, mode: Mode) -> FinancialSnapshot: ...


class LiveProvider:
    def get(self, ticker: str, mode: Mode) -> FinancialSnapshot:
        quote = market.fetch_quote(ticker, lag_days=settings.education_lag_days if mode == "education" else None)
        facts = sec_edgar.fetch_company_facts(ticker)
        annual = sec_edgar.parse_annual_records(facts)
        if not quote.company_name:
            quote.company_name = facts.get("entityName") or ticker.upper()
        if not quote.shares_outstanding:
            quote.shares_outstanding = sec_edgar.shares_outstanding(facts)
        return FinancialSnapshot(
            ticker=ticker.upper(), quote=quote, annual=annual, mode=mode,
            sources={"price": "Yahoo Finance via yfinance", "financials": "SEC EDGAR XBRL company facts"},
            fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
