"""Builds a FinancialSnapshot from the market quote + SEC filings, with a TTL cache in the DB."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from ..config import settings
from ..models import FinancialSnapshot, Mode
import logging

from . import finnhub, fmp, market, sec_edgar

log = logging.getLogger(__name__)


class SnapshotProvider(Protocol):
    def get(self, ticker: str, mode: Mode) -> FinancialSnapshot: ...


class LiveProvider:
    """Keyless sources first (Yahoo, SEC). Cloud hosts are often refused by both, so free-key
    providers (Finnhub for live quotes, FMP for quotes, history and statements) are tried next."""

    def _quote(self, ticker: str, mode: Mode):
        lag = settings.education_lag_days if mode == "education" else None
        errors = []
        attempts = [("Yahoo Finance via yfinance", lambda: market.fetch_quote(ticker, lag_days=lag))]
        if finnhub.enabled() and lag is None:
            attempts.append(("Finnhub", lambda: finnhub.fetch_quote(ticker)))
        if fmp.enabled():
            attempts.append(("Financial Modeling Prep", lambda: fmp.fetch_quote(ticker, lag_days=lag)))
        for name, fn in attempts:
            try:
                return fn(), name
            except Exception as exc:  # try the next source
                log.warning("%s quote failed for %s: %s", name, ticker, exc)
                errors.append(f"{name}: {exc}")
        raise market.MarketError("No price source answered. " + " | ".join(errors)[:400])

    def _financials(self, ticker: str):
        try:
            facts = sec_edgar.fetch_company_facts(ticker)
            return sec_edgar.parse_annual_records(facts), facts, "SEC EDGAR XBRL company facts"
        except Exception as exc:
            if not fmp.enabled() or isinstance(exc, sec_edgar.SecError) and "not found" in str(exc):
                raise
            log.warning("SEC failed for %s, using FMP statements: %s", ticker, exc)
            return fmp.fetch_annual_records(ticker), {}, "Financial Modeling Prep (5 FY, free plan)"

    def get(self, ticker: str, mode: Mode) -> FinancialSnapshot:
        quote, price_source = self._quote(ticker, mode)
        annual, facts, fin_source = self._financials(ticker)
        if not quote.company_name:
            quote.company_name = facts.get("entityName") or ticker.upper()
        if not quote.shares_outstanding and facts:
            quote.shares_outstanding = sec_edgar.shares_outstanding(facts)
        return FinancialSnapshot(
            ticker=ticker.upper(), quote=quote, annual=annual, mode=mode,
            sources={"price": price_source, "financials": fin_source},
            fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
