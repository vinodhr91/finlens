"""Turns a FinancialSnapshot into the audit response. Pure given the snapshot and retriever."""
from __future__ import annotations

from . import metrics as m
from .config import DISCLAIMER
from .frameworks import LENS_IDS, LENSES
from .models import AuditResponse, Excerpt, FinancialSnapshot, FrameworkCard, MetricRow, MetricValue, StockHeader
from .rag.retriever import Retriever


def compute_metrics(s: FinancialSnapshot) -> dict[str, MetricValue]:
    a, q = s.annual, s.quote
    rec = m.latest(a)
    price_label = f"Close on {q.price_date} (education mode)" if s.mode == "education" else f"As of {q.price_date}"
    if q.eps_ttm is not None:
        eps, eps_label = q.eps_ttm, "Price ÷ trailing-12-month EPS"
    else:
        eps = rec.eps_diluted if rec else None
        eps_label = f"Price ÷ FY{rec.fiscal_year} diluted EPS" if rec else "Price ÷ FY diluted EPS"
    pe = m.price_to_earnings(q.price, eps, eps_label)
    pb = m.price_to_book(q.price, rec.total_equity if rec else None, q.shares_outstanding,
                         f"Price ÷ FY{rec.fiscal_year} book value per share" if rec else "Latest FY")
    growth = m.eps_cagr(a, 5)
    out = {
        "price": MetricValue(value=q.price, display="Not available" if q.price is None else f"${q.price:,.2f}",
                             period=price_label, source=s.sources.get("price", "Market data"), formula="quoted price",
                             inputs={"price": q.price}),
        "market_cap": m.market_cap(q.price, q.shares_outstanding, price_label),
        "pe": pe,
        "pe_x_pb": m.pe_times_pb(pe, pb),
        "debt_to_equity": m.debt_to_equity(rec),
        "current_ratio": m.current_ratio(rec),
        "net_loss_years": m.net_loss_years(a, 10),
        "roe_range": m.range_metric(m.roe_series(a, 10), 10, "net income / average total equity, each FY", "ROE"),
        "operating_margin_trend": m.trend_metric(m.operating_margin_series(a, 5), 5, "operating income / revenue", "Operating margin"),
        "fcf_to_sales": m.fcf_to_sales(rec),
        "eps_cagr_5y": growth,
        "peg": m.peg(pe, growth),
        "lynch_category": m.lynch_category(growth, q.industry, a),
        "inventory_vs_sales": m.inventory_vs_sales_growth(a),
        "net_cash": m.net_cash(rec),
        "revenue_growth_min": m.lowest_metric(m.revenue_growth_series(a, 10), 10, "revenue / prior-year revenue − 1, each FY", "Revenue growth"),
        "roce_min": m.lowest_metric(m.roce_series(a, 10), 10, "operating income / (total assets − current liabilities), each FY", "ROCE"),
        "ocf_to_ebitda": m.ocf_to_ebitda(rec),
        "cfo_to_profit": m.cumulative_cfo_to_profit(a, 10),
    }
    fin = s.sources.get("financials", "")
    if fin and not fin.startswith("SEC"):  # label numbers with the source actually used
        label = "FMP statements" if "Modeling Prep" in fin else fin
        for v in out.values():
            v.source = v.source.replace(m.SEC, label)
    return out


def build_audit(s: FinancialSnapshot, lens: str, retriever: Retriever) -> tuple[AuditResponse, list[dict]]:
    """Returns the response and a retrieval log (one entry per row) for persistence."""
    values = compute_metrics(s)
    lens_ids = LENS_IDS if lens == "all" else (lens,)
    cards, retrievals = [], []
    for lid in lens_ids:
        spec = LENSES[lid]
        rows = []
        for row in spec.rows:
            hits = retriever.retrieve(row.query, lid, k=2)
            retrievals.append({"lens": lid, "metric_key": row.key, "query": row.query,
                               "chunk_ids": [c.id for c, _ in hits], "similarities": [sim for _, sim in hits]})
            excerpts = [Excerpt(chunk_id=c.id, text=c.display_text, book=c.book, label=c.label, similarity=sim) for c, sim in hits]
            rows.append(MetricRow(key=row.key, name=row.name, reported=values[row.key], baseline=row.baseline, excerpts=excerpts))
        cards.append(FrameworkCard(lens=lid, title=spec.title, book=spec.book, rows=rows, reference_list=list(spec.reference_list)))
    header = StockHeader(ticker=s.ticker, company_name=s.quote.company_name, sector=s.quote.sector, exchange=s.quote.exchange,
                         price=values["price"], market_cap=values["market_cap"], pe=values["pe"], mode=s.mode, fetched_at=s.fetched_at)
    resp = AuditResponse(disclaimer=DISCLAIMER, lens=lens, header=header, cards=cards, retrieval_backend=retriever.backend)
    return resp, retrievals
