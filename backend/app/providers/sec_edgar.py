"""SEC EDGAR XBRL company facts: free, no key, ~10-15 years of 10-K data.

SEC requires a descriptive User-Agent (set SEC_USER_AGENT) and allows up to
10 requests/second. Docs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
"""
from __future__ import annotations

import time
from datetime import date
from functools import lru_cache
from typing import Any, Optional

import httpx

from ..config import settings
from ..models import AnnualRecord

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

# Tags tried in order; the first that reports a value for a fiscal year wins.
FLOW_TAGS: dict[str, tuple[str, ...]] = {
    "revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax"),
    "operating_income": ("OperatingIncomeLoss",),
    "net_income": ("NetIncomeLoss", "ProfitLoss"),
    "depreciation_amortization": ("DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
                                  "DepreciationAmortizationAndAccretionNet", "Depreciation"),
    "operating_cash_flow": ("NetCashProvidedByUsedInOperatingActivities",
                            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
}
EPS_TAGS = ("EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted")
INSTANT_TAGS: dict[str, tuple[str, ...]] = {
    "total_assets": ("Assets",),
    "current_assets": ("AssetsCurrent",),
    "current_liabilities": ("LiabilitiesCurrent",),
    "total_equity": ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
    "inventory": ("InventoryNet",),
}
# Debt is summed from components; LongTermDebt (which includes the current part)
# is used only when the noncurrent/current split is not reported.
DEBT_PARTS = ("LongTermDebtNoncurrent", "LongTermDebtCurrent", "CommercialPaper", "ShortTermBorrowings")
DEBT_FALLBACK = ("LongTermDebt", "DebtInstrumentCarryingAmount")
CASH_PARTS = ("CashAndCashEquivalentsAtCarryingValue", "ShortTermInvestments", "MarketableSecuritiesCurrent",
              "AvailableForSaleSecuritiesDebtSecuritiesCurrent")


class SecError(RuntimeError):
    pass


def _client() -> httpx.Client:
    if not settings.sec_user_agent:
        raise SecError("Set SEC_USER_AGENT in backend/.env (SEC requires a name and contact email).")
    return httpx.Client(headers={"User-Agent": settings.sec_user_agent, "Accept-Encoding": "gzip"}, timeout=20)


# Used only if SEC's ticker list (www.sec.gov, which blocks some cloud hosts) can't be fetched.
# The company name shown in the app comes back from SEC with the facts, so a wrong entry would be visible.
KNOWN_CIKS = {"AAPL": 320193, "MSFT": 789019, "TSLA": 1318605, "NVDA": 1045810,
              "AMZN": 1018724, "GOOGL": 1652044, "GOOG": 1652044, "META": 1326801}


def _get(url: str) -> httpx.Response:
    """GET with a short retry on rate limits and transient server errors."""
    with _client() as c:
        for attempt in range(3):
            r = c.get(url)
            if r.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                r.raise_for_status()
                return r
            time.sleep(1.5 * (attempt + 1))
    raise AssertionError("unreachable")


@lru_cache(maxsize=1)
def _ticker_map() -> dict[str, int]:
    r = _get(TICKERS_URL)
    return {row["ticker"].upper(): int(row["cik_str"]) for row in r.json().values()}


def cik_for(ticker: str) -> int:
    t = ticker.upper().replace(".", "-")
    try:
        cik = _ticker_map().get(t)
    except httpx.HTTPError:
        cik = KNOWN_CIKS.get(t)
        if cik is None:
            raise
    if cik is None:
        raise SecError(f"Ticker {ticker} not found in SEC's company list")
    return cik


def fetch_company_facts(ticker: str) -> dict[str, Any]:
    return _get(FACTS_URL.format(cik=cik_for(ticker))).json()


# ---------- parsing (pure, unit-tested with fixtures) ----------

def _days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _annual_entries(facts: dict, tag: str, unit: str) -> list[dict]:
    try:
        entries = facts["facts"]["us-gaap"][tag]["units"][unit]
    except KeyError:
        return []
    return [e for e in entries if str(e.get("form", "")).startswith("10-K")]


def _flow_by_end(facts: dict, tag: str, unit: str = "USD") -> dict[str, float]:
    """Full-year values keyed by period end date; latest filing wins on restatements."""
    out: dict[str, tuple[str, float]] = {}
    for e in _annual_entries(facts, tag, unit):
        if "start" not in e or not 340 <= _days(e["start"], e["end"]) <= 380:
            continue
        prev = out.get(e["end"])
        if prev is None or e.get("filed", "") >= prev[0]:
            out[e["end"]] = (e.get("filed", ""), float(e["val"]))
    return {k: v for k, (_, v) in out.items()}


def _instant_by_end(facts: dict, tag: str, unit: str = "USD") -> dict[str, float]:
    out: dict[str, tuple[str, float]] = {}
    for e in _annual_entries(facts, tag, unit):
        if "start" in e:
            continue
        prev = out.get(e["end"])
        if prev is None or e.get("filed", "") >= prev[0]:
            out[e["end"]] = (e.get("filed", ""), float(e["val"]))
    return {k: v for k, (_, v) in out.items()}


def _first(facts: dict, tags: tuple[str, ...], end: str, instant: bool, unit: str = "USD") -> Optional[float]:
    for tag in tags:
        series = (_instant_by_end if instant else _flow_by_end)(facts, tag, unit)
        if end in series:
            return series[end]
    return None


def parse_annual_records(facts: dict, max_years: int = 11) -> list[AnnualRecord]:
    """Build newest-first fiscal-year records. Fiscal year = calendar year of the period end."""
    ends: set[str] = set()
    for key in ("revenue", "net_income"):
        for tag in FLOW_TAGS[key]:
            ends.update(_flow_by_end(facts, tag).keys())
    by_year: dict[int, str] = {}
    for end in sorted(ends):
        by_year[int(end[:4])] = end  # one record per fiscal year: the latest period end in that year
    records = []
    for fy in sorted(by_year, reverse=True)[:max_years]:
        end = by_year[fy]
        rec: dict[str, Any] = {"fiscal_year": fy, "period_end": end}
        for field, tags in FLOW_TAGS.items():
            rec[field] = _first(facts, tags, end, instant=False)
        rec["eps_diluted"] = _first(facts, EPS_TAGS, end, instant=False, unit="USD/shares")
        for field, tags in INSTANT_TAGS.items():
            rec[field] = _first(facts, tags, end, instant=True)
        rec["total_debt"] = _total_debt(facts, end)
        cash = [_first(facts, (t,), end, instant=True) for t in CASH_PARTS]
        rec["cash_and_short_term_investments"] = None if cash[0] is None else sum(c or 0 for c in cash)
        records.append(AnnualRecord(**rec))
    return records


def _total_debt(facts: dict, end: str) -> Optional[float]:
    noncurrent, current, cp, stb = (_first(facts, (t,), end, instant=True) for t in DEBT_PARTS)
    short = [v for v in (cp, stb) if v is not None]
    if noncurrent is not None or current is not None:
        return (noncurrent or 0) + (current or 0) + sum(short)
    fallback = _first(facts, DEBT_FALLBACK, end, instant=True)
    if fallback is not None:
        return fallback + sum(short)
    return sum(short) if short else None


def shares_outstanding(facts: dict) -> Optional[float]:
    try:
        entries = facts["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"]
    except KeyError:
        return None
    latest = max(entries, key=lambda e: (e["end"], e.get("filed", "")), default=None)
    return float(latest["val"]) if latest else None
