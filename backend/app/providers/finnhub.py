"""Finnhub (free key, cloud-friendly): live quote and company profile for any US ticker.
Free plan: 60 calls/minute. Historical candles are not on the free plan, so education mode
uses FMP or Yahoo instead. https://finnhub.io/docs/api
"""
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..config import settings
from ..models import Quote

BASE = "https://finnhub.io/api/v1"


class FinnhubError(RuntimeError):
    pass


def enabled() -> bool:
    return bool(settings.finnhub_api_key)


def _get(path: str, **params) -> dict:
    r = httpx.get(f"{BASE}/{path}", params=params, headers={"X-Finnhub-Token": settings.finnhub_api_key}, timeout=15)
    r.raise_for_status()
    return r.json()


def fetch_quote(ticker: str) -> Quote:
    if not enabled():
        raise FinnhubError("FINNHUB_API_KEY is not set")
    q = _get("quote", symbol=ticker)
    if not q.get("c"):
        raise FinnhubError(f"No Finnhub quote for {ticker}")
    prof = _get("stock/profile2", symbol=ticker) or {}
    shares = prof.get("shareOutstanding")
    when = datetime.fromtimestamp(q["t"], tz=timezone.utc).date().isoformat() if q.get("t") else None
    return Quote(company_name=prof.get("name") or "", sector=None, industry=prof.get("finnhubIndustry"),
                 exchange=prof.get("exchange"), price=float(q["c"]), price_date=when,
                 shares_outstanding=float(shares) * 1e6 if shares else None, eps_ttm=None)
