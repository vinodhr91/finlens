"""The four lenses: which metrics each shows, the corpus baseline beside each,
and the retrieval query used to fetch its explanatory corpus note.

Baselines come from corpus/finlens_corpus.json as supplied by the project owner.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LENS_IDS = ("graham", "dorsey", "lynch", "mukherjea")


@dataclass(frozen=True)
class RowSpec:
    key: str
    name: str
    baseline: str
    query: str
    expected_chunk: str  # used by the retrieval eval


@dataclass(frozen=True)
class LensSpec:
    id: str
    title: str
    book: str
    rows: tuple[RowSpec, ...]
    reference_list: tuple[str, ...] = field(default_factory=tuple)


LENSES: dict[str, LensSpec] = {
    "graham": LensSpec(
        id="graham", title="Benjamin Graham", book="The Intelligent Investor · Security Analysis",
        rows=(
            RowSpec("pe", "P/E", "≤ 15.0x", "price to earnings multiple past earnings valuation", "graham-1.1"),
            RowSpec("pe_x_pb", "P/E × P/B", "≤ 22.5", "price to book combined with earnings multiple", "graham-1.1"),
            RowSpec("debt_to_equity", "Debt-to-Equity", "≤ 0.50x", "debt to equity leverage solvency downturns", "graham-1.2"),
            RowSpec("current_ratio", "Current ratio", "≥ 2.0x", "working capital current ratio short-term liabilities", "graham-1.2"),
            RowSpec("net_loss_years", "Net-loss years", "0 in the past decade", "earnings stability record of positive earnings decade", "graham-1.3"),
        )),
    "dorsey": LensSpec(
        id="dorsey", title="Pat Dorsey", book="The Five Rules for Successful Stock Investing",
        reference_list=("Intangible assets", "Switching costs", "Network effect", "Cost advantage"),
        rows=(
            RowSpec("roe_range", "Return on equity", "≥ 15.0%, consistent", "return on equity excess returns competitive advantage moat", "dorsey-2.2"),
            RowSpec("operating_margin_trend", "Operating margin", "Stable / expanding", "operating margins durable competitive advantages moat sources", "dorsey-2.2"),
            RowSpec("fcf_to_sales", "FCF / Sales", "≥ 5.0%", "free cash flow operating cash flow exceeds capital expenditures", "dorsey-2.3"),
        )),
    "lynch": LensSpec(
        id="lynch", title="Peter Lynch", book="One Up On Wall Street",
        rows=(
            RowSpec("eps_cagr_5y", "EPS CAGR (5 FY)", "Stalwart 10–12% · Fast Grower 20–25%+", "EPS growth rate categories stalwart fast grower", "lynch-3.2"),
            RowSpec("peg", "PEG ratio", "< 1.0x", "PEG ratio P/E multiple proportional to EPS growth rate", "lynch-3.1"),
            RowSpec("lynch_category", "Company category", "Six categories (rule-based)", "business categories stalwart fast grower cyclical turnaround", "lynch-3.2"),
            RowSpec("inventory_vs_sales", "Inventory vs sales growth", "Inventory growth ≤ sales growth", "inventories outpacing revenue growth demand", "lynch-3.3"),
            RowSpec("net_cash", "Net cash", "Net cash cushion", "cash to debt position balance sheet net cash", "lynch-3.3"),
        )),
    "mukherjea": LensSpec(
        id="mukherjea", title="Saurabh Mukherjea", book="Coffee Can Investing",
        rows=(
            RowSpec("revenue_growth_min", "Revenue growth", "≥ 10.0% every year (10 yrs)", "double-digit revenue growth top-line expansion ten years", "mukherjea-4.1"),
            RowSpec("roce_min", "Pre-tax ROCE", "≥ 15.0% every year (10 yrs)", "return on capital employed above cost of capital", "mukherjea-4.1"),
            RowSpec("ocf_to_ebitda", "Operating cash flow / EBITDA", "≥ 70–80%", "reinvestment cash conversion operating cash flow EBITDA", "mukherjea-4.2"),
            RowSpec("cfo_to_profit", "Cumulative CFO / net profit", "≈ 1.0x (matching)", "cash flow matching reported profit earnings quality", "mukherjea-4.3"),
        )),
}

LENS_LABELS = {
    "all": "Universal Synthesis (All 4)",
    "graham": "Benjamin Graham Lens",
    "dorsey": "Pat Dorsey Lens",
    "lynch": "Peter Lynch Lens",
    "mukherjea": "Saurabh Mukherjee Lens",
}
