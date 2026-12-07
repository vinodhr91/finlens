"""Market quote via yfinance (free, no key). Unofficial Yahoo Finance wrapper:
fine for a private demo, not licensed for commercial redistribution."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from ..models import Quote


class MarketError(RuntimeError):
    pass


def fetch_quote(ticker: str, lag_days: Optional[int] = None) -> Quote:
    """lag_days=None: latest price. lag_days=90: last close on or before today − 90 days
    (education mode, per SEBI's Jan 2025 circular on price data in educational content)."""
    import yfinance as yf

    t = yf.Ticker(ticker)
    try:
        info = t.info or {}
    except Exception:
        info = {}  # Yahoo often returns nothing to cloud hosts; fall back to price history below
    name = info.get("longName") or info.get("shortName") or ""

    if lag_days:
        cutoff = date.today() - timedelta(days=lag_days)
        hist = t.history(start=cutoff - timedelta(days=10), end=cutoff + timedelta(days=1), auto_adjust=False)
        if hist.empty:
            raise MarketError(f"No price history around {cutoff} for {ticker}")
        price = float(hist["Close"].iloc[-1])
        price_date = hist.index[-1].date().isoformat()
    else:
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        price_date = date.today().isoformat()
        if price is None:
            hist = t.history(period="10d", auto_adjust=False)
            if hist.empty:
                raise MarketError(f"No market data found for {ticker}")
            price = hist["Close"].iloc[-1]
            price_date = hist.index[-1].date().isoformat()
        price = float(price)

    return Quote(
        company_name=name,  # empty when Yahoo's quote lookup failed; filled from SEC filings
        sector=info.get("sector"), industry=info.get("industry"),
        exchange=info.get("exchange"), price=price, price_date=price_date,
        shares_outstanding=info.get("sharesOutstanding"),
        eps_ttm=None if lag_days else info.get("trailingEps"),
    )
