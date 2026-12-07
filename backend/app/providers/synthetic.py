"""Offline demo + test data: a synthetic company ("SYNTH") with round, hand-checkable numbers, in SEC company-facts shape.

FY2015-FY2025, fiscal year ends Dec 31. Revenue grows exactly 10%/yr from 100.
Operating income = 20% of revenue. Net income = 15% of revenue, except FY2017 = -5 (a loss year).
Diluted EPS = net income / 10. D&A 5, CFO = net income + 5, capex 4 every year.
Balance sheet every year: assets 200, current assets 60, current liabilities 30, equity 100,
LT debt noncurrent 40 + current 10, cash 30 + short-term investments 20, inventory 10 × 1.05^(n).
Also contains noise the parser must ignore: a quarterly 10-Q entry, a 3-month 10-K entry,
and an older superseded filing for FY2024 revenue.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.models import FinancialSnapshot, Quote
from app.providers.sec_edgar import parse_annual_records

YEARS = list(range(2015, 2026))


def revenue(y: int) -> float:
    return 100 * 1.1 ** (y - 2015)


def net_income(y: int) -> float:
    return -5.0 if y == 2017 else 0.15 * revenue(y)


def _flow(y, val, filed=None, form="10-K"):
    return {"start": f"{y}-01-01", "end": f"{y}-12-31", "val": val, "fy": y, "fp": "FY", "form": form,
            "filed": filed or f"{y + 1}-02-15"}


def _inst(y, val):
    return {"end": f"{y}-12-31", "val": val, "fy": y, "fp": "FY", "form": "10-K", "filed": f"{y + 1}-02-15"}


def company_facts() -> dict:
    def flows(fn):
        return {"units": {"USD": [_flow(y, fn(y)) for y in YEARS]}}

    def insts(fn):
        return {"units": {"USD": [_inst(y, fn(y)) for y in YEARS]}}

    rev = flows(revenue)
    rev["units"]["USD"] += [
        {"start": "2025-07-01", "end": "2025-09-30", "val": 1.0, "form": "10-Q", "filed": "2025-11-01"},
        {"start": "2025-10-01", "end": "2025-12-31", "val": 2.0, "form": "10-K", "filed": "2026-02-15"},
        _flow(2024, 999.0, filed="2025-01-01"),  # superseded by the later filing
    ]
    gaap = {
        "RevenueFromContractWithCustomerExcludingAssessedTax": rev,
        "OperatingIncomeLoss": flows(lambda y: 0.2 * revenue(y)),
        "NetIncomeLoss": flows(net_income),
        "EarningsPerShareDiluted": {"units": {"USD/shares": [_flow(y, net_income(y) / 10) for y in YEARS]}},
        "DepreciationDepletionAndAmortization": flows(lambda y: 5.0),
        "NetCashProvidedByUsedInOperatingActivities": flows(lambda y: net_income(y) + 5),
        "PaymentsToAcquirePropertyPlantAndEquipment": flows(lambda y: 4.0),
        "Assets": insts(lambda y: 200.0),
        "AssetsCurrent": insts(lambda y: 60.0),
        "LiabilitiesCurrent": insts(lambda y: 30.0),
        "StockholdersEquity": insts(lambda y: 100.0),
        "LongTermDebtNoncurrent": insts(lambda y: 40.0),
        "LongTermDebtCurrent": insts(lambda y: 10.0),
        "CashAndCashEquivalentsAtCarryingValue": insts(lambda y: 30.0),
        "ShortTermInvestments": insts(lambda y: 20.0),
        "InventoryNet": insts(lambda y: 10 * 1.05 ** (y - 2015)),
    }
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
        {"end": "2026-01-31", "val": 10.0, "form": "10-K", "filed": "2026-02-15"}]}}}
    return {"cik": 1, "entityName": "Synthetic Co", "facts": {"us-gaap": gaap, "dei": dei}}


def snapshot(mode: str = "live", price: float = 50.0) -> FinancialSnapshot:
    return FinancialSnapshot(
        ticker="SYNTH",
        quote=Quote(company_name="Synthetic Co", sector="Technology", industry="Software—Application",
                    exchange="NMS", price=price, price_date="2026-12-07", shares_outstanding=10.0, eps_ttm=None),
        annual=parse_annual_records(company_facts()), mode=mode,
        sources={"price": "Synthetic fixture", "financials": "Synthetic fixture"},
        fetched_at=datetime(2026, 12, 7, tzinfo=timezone.utc).isoformat(),
    )
