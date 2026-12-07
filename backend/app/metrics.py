"""Deterministic financial ratio math. Pure functions, no I/O, no LLM.

Every function returns a MetricValue carrying the inputs and formula used,
so a reviewer can re-derive the number from the filing.
"""
from __future__ import annotations

from typing import Callable, Optional, Sequence

from .models import AnnualRecord, MetricValue

SEC = "SEC 10-K"
MIXED = "Market price + SEC 10-K"


def _fmt_x(v: float) -> str:
    return f"{v:,.2f}x"


def _fmt_pct(v: float) -> str:
    return f"{v * 100:,.1f}%"


def _fmt_signed_pct(v: float) -> str:
    return f"{v * 100:+.1f}%"


def fmt_usd(v: float) -> str:
    a = abs(v)
    sign = "-" if v < 0 else ""
    for div, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if a >= div:
            return f"{sign}${a / div:,.2f} {suffix}"
    return f"{sign}${a:,.2f}"


def _na(period: str, source: str, formula: str, reason: str, inputs: Optional[dict] = None) -> MetricValue:
    return MetricValue(value=None, display="Not available", period=period, source=source,
                       formula=formula, inputs=inputs or {}, unavailable_reason=reason)


def _fy(rec: AnnualRecord) -> str:
    return f"FY{rec.fiscal_year}"


def safe_div(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return a / b


def latest(annual: Sequence[AnnualRecord]) -> Optional[AnnualRecord]:
    return annual[0] if annual else None


def window(annual: Sequence[AnnualRecord], years: int) -> list[AnnualRecord]:
    return list(annual[:years])


def span_label(recs: Sequence[AnnualRecord], wanted: int) -> str:
    if not recs:
        return f"0 of {wanted} FY available"
    first, last = recs[-1].fiscal_year, recs[0].fiscal_year
    label = f"FY{first}–FY{last}"
    if len(recs) < wanted:
        label += f" · {len(recs)} of {wanted} FY available"
    return label


# ---------- valuation ----------

def price_to_earnings(price: Optional[float], eps: Optional[float], eps_label: str) -> MetricValue:
    f = "price / diluted EPS"
    inputs = {"price": price, "eps": eps}
    if price is None or eps is None:
        return _na(eps_label, MIXED, f, "Price or EPS missing", inputs)
    if eps <= 0:
        return _na(eps_label, MIXED, f, "EPS is zero or negative, so P/E is undefined", inputs)
    v = price / eps
    return MetricValue(value=v, display=_fmt_x(v), period=eps_label, source=MIXED, formula=f, inputs=inputs)


def price_to_book(price: Optional[float], equity: Optional[float], shares: Optional[float], period: str) -> MetricValue:
    f = "price / (total equity / shares outstanding)"
    inputs = {"price": price, "total_equity": equity, "shares_outstanding": shares}
    bvps = safe_div(equity, shares)
    if price is None or bvps is None:
        return _na(period, MIXED, f, "Price, equity or share count missing", inputs)
    if bvps <= 0:
        return _na(period, MIXED, f, "Book value is zero or negative, so P/B is undefined", inputs)
    v = price / bvps
    return MetricValue(value=v, display=_fmt_x(v), period=period, source=MIXED, formula=f, inputs=inputs)


def pe_times_pb(pe: MetricValue, pb: MetricValue) -> MetricValue:
    f = "P/E × P/B"
    inputs = {"pe": pe.value, "pb": pb.value}
    if pe.value is None or pb.value is None:
        return _na(pb.period, MIXED, f, "P/E or P/B not available", inputs)
    v = pe.value * pb.value
    return MetricValue(value=v, display=f"{v:,.1f}", period=pb.period, source=MIXED, formula=f, inputs=inputs)


def market_cap(price: Optional[float], shares: Optional[float], period: str) -> MetricValue:
    f = "price × shares outstanding"
    inputs = {"price": price, "shares_outstanding": shares}
    if price is None or shares is None:
        return _na(period, MIXED, f, "Price or share count missing", inputs)
    v = price * shares
    return MetricValue(value=v, display=fmt_usd(v), period=period, source=MIXED, formula=f, inputs=inputs)


# ---------- balance sheet ----------

def debt_to_equity(rec: Optional[AnnualRecord]) -> MetricValue:
    f = "total debt / total equity"
    if rec is None:
        return _na("Latest FY", SEC, f, "No annual filings found")
    inputs = {"total_debt": rec.total_debt, "total_equity": rec.total_equity}
    if rec.total_debt is None or rec.total_equity is None:
        return _na(_fy(rec), SEC, f, "Debt or equity not reported in XBRL facts", inputs)
    if rec.total_equity <= 0:
        return _na(_fy(rec), SEC, f, "Equity is zero or negative, so D/E is undefined", inputs)
    v = rec.total_debt / rec.total_equity
    return MetricValue(value=v, display=_fmt_x(v), period=_fy(rec), source=SEC, formula=f, inputs=inputs)


def current_ratio(rec: Optional[AnnualRecord]) -> MetricValue:
    f = "current assets / current liabilities"
    if rec is None:
        return _na("Latest FY", SEC, f, "No annual filings found")
    inputs = {"current_assets": rec.current_assets, "current_liabilities": rec.current_liabilities}
    v = safe_div(rec.current_assets, rec.current_liabilities)
    if v is None:
        return _na(_fy(rec), SEC, f, "Current assets or liabilities not reported", inputs)
    return MetricValue(value=v, display=_fmt_x(v), period=_fy(rec), source=SEC, formula=f, inputs=inputs)


def net_cash(rec: Optional[AnnualRecord]) -> MetricValue:
    f = "cash + short-term investments − total debt"
    if rec is None:
        return _na("Latest FY", SEC, f, "No annual filings found")
    inputs = {"cash_and_short_term_investments": rec.cash_and_short_term_investments, "total_debt": rec.total_debt}
    if rec.cash_and_short_term_investments is None or rec.total_debt is None:
        return _na(_fy(rec), SEC, f, "Cash or debt not reported", inputs)
    v = rec.cash_and_short_term_investments - rec.total_debt
    return MetricValue(value=v, display=fmt_usd(v), period=_fy(rec), source=SEC, formula=f, inputs=inputs)


# ---------- earnings history ----------

def net_loss_years(annual: Sequence[AnnualRecord], years: int = 10) -> MetricValue:
    f = "count of fiscal years with net income < 0"
    recs = [r for r in window(annual, years) if r.net_income is not None]
    if not recs:
        return _na(f"Last {years} FY", SEC, f, "Net income not reported")
    losses = sum(1 for r in recs if r.net_income < 0)
    return MetricValue(value=float(losses), display=f"{losses} of {len(recs)} FY",
                       period=span_label(recs, years), source=SEC, formula=f,
                       inputs={"years_counted": float(len(recs))})


def cagr(start: float, end: float, years: int) -> Optional[float]:
    if years <= 0 or start is None or end is None or start <= 0 or end <= 0:
        return None
    return (end / start) ** (1 / years) - 1


def eps_cagr(annual: Sequence[AnnualRecord], years: int = 5) -> MetricValue:
    f = "(EPS_latest / EPS_start)^(1/n) − 1"
    recs = [r for r in window(annual, years + 1) if r.eps_diluted is not None]
    if len(recs) < 2:
        return _na(f"{years} FY", SEC, f, "Fewer than two years of diluted EPS")
    n = recs[0].fiscal_year - recs[-1].fiscal_year
    inputs = {"eps_start": recs[-1].eps_diluted, "eps_latest": recs[0].eps_diluted, "years": float(n)}
    v = cagr(recs[-1].eps_diluted, recs[0].eps_diluted, n)
    period = f"FY{recs[-1].fiscal_year}–FY{recs[0].fiscal_year} ({n} yrs)"
    if n < years:
        period += f" · {n} of {years} yrs available"
    if v is None:
        return _na(period, SEC, f, "Start or end EPS is zero or negative, so CAGR is undefined", inputs)
    return MetricValue(value=v, display=_fmt_pct(v), period=period, source=SEC, formula=f, inputs=inputs)


def peg(pe: MetricValue, growth: MetricValue) -> MetricValue:
    f = "P/E ÷ (EPS CAGR × 100)"
    inputs = {"pe": pe.value, "eps_cagr_pct": None if growth.value is None else growth.value * 100}
    if pe.value is None or growth.value is None:
        return _na(growth.period, MIXED, f, "P/E or EPS growth not available", inputs)
    if growth.value <= 0:
        return _na(growth.period, MIXED, f, "EPS growth is zero or negative, so PEG is undefined", inputs)
    v = pe.value / (growth.value * 100)
    return MetricValue(value=v, display=_fmt_x(v), period=growth.period, source=MIXED, formula=f, inputs=inputs)


# ---------- returns and margins ----------

def _series(annual: Sequence[AnnualRecord], years: int, fn: Callable[[int], Optional[float]]) -> list[tuple[int, float]]:
    out = []
    for i, rec in enumerate(window(annual, years)):
        v = fn(i)
        if v is not None:
            out.append((rec.fiscal_year, v))
    return out


def roe_series(annual: Sequence[AnnualRecord], years: int = 10) -> list[tuple[int, float]]:
    """ROE = net income / average equity (ending equity when no prior year)."""
    def f(i: int) -> Optional[float]:
        rec = annual[i]
        if rec.net_income is None or rec.total_equity is None:
            return None
        prev = annual[i + 1].total_equity if i + 1 < len(annual) else None
        denom = (rec.total_equity + prev) / 2 if prev is not None else rec.total_equity
        return None if denom <= 0 else rec.net_income / denom
    return _series(annual, years, f)


def roce_series(annual: Sequence[AnnualRecord], years: int = 10) -> list[tuple[int, float]]:
    """Pre-tax ROCE = operating income (EBIT) / (total assets − current liabilities)."""
    def f(i: int) -> Optional[float]:
        r = annual[i]
        if r.operating_income is None or r.total_assets is None or r.current_liabilities is None:
            return None
        ce = r.total_assets - r.current_liabilities
        return None if ce <= 0 else r.operating_income / ce
    return _series(annual, years, f)


def operating_margin_series(annual: Sequence[AnnualRecord], years: int = 10) -> list[tuple[int, float]]:
    return _series(annual, years, lambda i: safe_div(annual[i].operating_income, annual[i].revenue))


def revenue_growth_series(annual: Sequence[AnnualRecord], years: int = 10) -> list[tuple[int, float]]:
    def f(i: int) -> Optional[float]:
        if i + 1 >= len(annual):
            return None
        cur, prev = annual[i].revenue, annual[i + 1].revenue
        return None if cur is None or not prev or prev <= 0 else cur / prev - 1
    return _series(annual, years, f)


def _span(series: list[tuple[int, float]], wanted: int) -> str:
    first, last = series[-1][0], series[0][0]
    label = f"FY{first}–FY{last}"
    if len(series) < wanted:
        label += f" · {len(series)} of {wanted} FY available"
    return label


def range_metric(series: list[tuple[int, float]], wanted: int, formula: str, what: str) -> MetricValue:
    if not series:
        return _na(f"Last {wanted} FY", SEC, formula, f"{what} inputs not reported")
    vals = [v for _, v in series]
    lo, hi = min(vals), max(vals)
    return MetricValue(value=lo, display=f"{_fmt_pct(lo)} – {_fmt_pct(hi)}", period="Range, " + _span(series, wanted),
                       source=SEC, formula=formula,
                       inputs={f"FY{y}": v for y, v in series})


def lowest_metric(series: list[tuple[int, float]], wanted: int, formula: str, what: str) -> MetricValue:
    if not series:
        return _na(f"Last {wanted} FY", SEC, formula, f"{what} inputs not reported")
    year, lo = min(series, key=lambda t: t[1])
    return MetricValue(value=lo, display=f"{_fmt_signed_pct(lo) if lo < 0 else _fmt_pct(lo)} (FY{year})",
                       period="Lowest single year, " + _span(series, wanted), source=SEC, formula=formula,
                       inputs={f"FY{y}": v for y, v in series})


def trend_metric(series: list[tuple[int, float]], wanted: int, formula: str, what: str) -> MetricValue:
    if not series:
        return _na(f"Last {wanted} FY", SEC, formula, f"{what} inputs not reported")
    (y_new, v_new), (y_old, v_old) = series[0], series[-1]
    return MetricValue(value=v_new, display=f"{_fmt_pct(v_old)} → {_fmt_pct(v_new)}",
                       period=f"FY{y_old} → FY{y_new}" + ("" if len(series) >= wanted else f" · {len(series)} of {wanted} FY available"),
                       source=SEC, formula=formula, inputs={f"FY{y}": v for y, v in series})


# ---------- cash flow ----------

def fcf_to_sales(rec: Optional[AnnualRecord]) -> MetricValue:
    f = "(operating cash flow − capex) / revenue"
    if rec is None:
        return _na("Latest FY", SEC, f, "No annual filings found")
    inputs = {"operating_cash_flow": rec.operating_cash_flow, "capex": rec.capex, "revenue": rec.revenue}
    if rec.operating_cash_flow is None or rec.capex is None or not rec.revenue:
        return _na(_fy(rec), SEC, f, "Cash flow, capex or revenue not reported", inputs)
    v = (rec.operating_cash_flow - abs(rec.capex)) / rec.revenue
    return MetricValue(value=v, display=_fmt_pct(v), period=_fy(rec), source=SEC, formula=f, inputs=inputs)


def ocf_to_ebitda(rec: Optional[AnnualRecord]) -> MetricValue:
    f = "operating cash flow / (operating income + D&A)"
    if rec is None:
        return _na("Latest FY", SEC, f, "No annual filings found")
    inputs = {"operating_cash_flow": rec.operating_cash_flow, "operating_income": rec.operating_income,
              "depreciation_amortization": rec.depreciation_amortization}
    if None in (rec.operating_cash_flow, rec.operating_income, rec.depreciation_amortization):
        return _na(_fy(rec), SEC, f, "Cash flow, operating income or D&A not reported", inputs)
    ebitda = rec.operating_income + rec.depreciation_amortization
    if ebitda <= 0:
        return _na(_fy(rec), SEC, f, "EBITDA is zero or negative, so the ratio is undefined", inputs)
    v = rec.operating_cash_flow / ebitda
    return MetricValue(value=v, display=_fmt_pct(v), period=_fy(rec), source=SEC, formula=f, inputs=inputs)


def cumulative_cfo_to_profit(annual: Sequence[AnnualRecord], years: int = 10) -> MetricValue:
    f = "Σ operating cash flow / Σ net income"
    recs = [r for r in window(annual, years) if r.operating_cash_flow is not None and r.net_income is not None]
    if not recs:
        return _na(f"Last {years} FY", SEC, f, "Cash flow or net income not reported")
    cfo, ni = sum(r.operating_cash_flow for r in recs), sum(r.net_income for r in recs)
    inputs = {"sum_operating_cash_flow": cfo, "sum_net_income": ni}
    if ni <= 0:
        return _na(span_label(recs, years), SEC, f, "Cumulative net income is zero or negative", inputs)
    v = cfo / ni
    return MetricValue(value=v, display=_fmt_x(v), period=span_label(recs, years), source=SEC, formula=f, inputs=inputs)


def inventory_vs_sales_growth(annual: Sequence[AnnualRecord]) -> MetricValue:
    f = "inventory YoY growth vs revenue YoY growth"
    if len(annual) < 2:
        return _na("Latest FY", SEC, f, "Fewer than two fiscal years available")
    cur, prev = annual[0], annual[1]
    inputs = {"inventory": cur.inventory, "inventory_prior": prev.inventory, "revenue": cur.revenue, "revenue_prior": prev.revenue}
    inv_g = None if cur.inventory is None or not prev.inventory else cur.inventory / prev.inventory - 1
    rev_g = None if cur.revenue is None or not prev.revenue else cur.revenue / prev.revenue - 1
    if inv_g is None or rev_g is None:
        return _na(_fy(cur), SEC, f, "Inventory not reported (common for software and services)", inputs)
    return MetricValue(value=inv_g - rev_g, display=f"{_fmt_signed_pct(inv_g)} vs {_fmt_signed_pct(rev_g)}",
                       period=f"FY{prev.fiscal_year} → FY{cur.fiscal_year}", source=SEC, formula=f, inputs=inputs)


# ---------- Lynch category (rule-based classification, not an assessment) ----------

CYCLICAL_INDUSTRY_WORDS = ("auto", "steel", "airline", "chemical", "oil", "gas", "mining", "metal",
                           "paper", "semiconductor equipment", "homebuild", "construction", "aluminum")


def lynch_category(growth: MetricValue, industry: Optional[str], annual: Sequence[AnnualRecord]) -> MetricValue:
    """Deterministic mapping. Bands extend the corpus figures (Stalwart 10–12%, Fast Grower 20–25%+)
    to cover every value: <10% Slow Grower, 10–20% Stalwart, ≥20% Fast Grower. Industry and loss
    history checks run first. Asset Plays need a manual balance-sheet read and are not assigned."""
    f = "industry check → recent-loss check → EPS CAGR bands (<10% / 10–20% / ≥20%)"
    ind = (industry or "").lower()
    recent = [r.net_income for r in annual[:3] if r.net_income is not None]
    inputs = {"eps_cagr": growth.value}
    if any(w in ind for w in CYCLICAL_INDUSTRY_WORDS):
        label, why = "Cyclical", f"Industry: {industry}"
    elif len(recent) >= 2 and recent[0] > 0 and any(v < 0 for v in recent[1:]):
        label, why = "Turnaround", "Net loss in one of the prior two FY, profit in latest FY"
    elif growth.value is None:
        return _na("Rule-based", SEC, f, "EPS growth not available", inputs)
    elif growth.value >= 0.20:
        label, why = "Fast Grower", f"EPS CAGR {_fmt_pct(growth.value)}"
    elif growth.value >= 0.10:
        label, why = "Stalwart", f"EPS CAGR {_fmt_pct(growth.value)}"
    else:
        label, why = "Slow Grower", f"EPS CAGR {_fmt_pct(growth.value)}"
    return MetricValue(value=None, display=label, period=f"Rule-based · {why}", source=SEC, formula=f, inputs=inputs)
