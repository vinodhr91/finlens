import json
from pathlib import Path

import pytest

from app import metrics as m
from app.audit import compute_metrics
from app.models import AnnualRecord
from tests.fixtures.synthetic import snapshot

GOLDEN = json.loads((Path(__file__).resolve().parents[1] / "evals" / "golden_metrics.json").read_text())


@pytest.mark.parametrize("case", GOLDEN["cases"], ids=lambda c: c["metric_key"])
def test_golden_metric(case):
    got = compute_metrics(snapshot())[case["metric_key"]].value
    assert got == pytest.approx(case["expected"], rel=GOLDEN["tolerance_rel"], abs=1e-9)


def test_negative_eps_gives_no_pe():
    v = m.price_to_earnings(100, -1.0, "x")
    assert v.value is None and "negative" in v.unavailable_reason


def test_negative_equity_gives_no_de():
    v = m.debt_to_equity(AnnualRecord(fiscal_year=2025, total_debt=10, total_equity=-5))
    assert v.value is None


def test_peg_undefined_for_shrinking_eps():
    pe = m.price_to_earnings(10, 1, "x")
    g = m.MetricValue(value=-0.05, display="", period="p", source="s", formula="f")
    assert m.peg(pe, g).value is None


def test_data_gap_is_labelled():
    recs = [AnnualRecord(fiscal_year=y, revenue=100.0 * (y - 2018), net_income=1.0) for y in range(2025, 2019, -1)]
    v = m.lowest_metric(m.revenue_growth_series(recs, 10), 10, "f", "Revenue")
    assert "of 10 FY available" in v.period


def test_lynch_category_bands():
    def g(x):
        return m.MetricValue(value=x, display="", period="", source="", formula="")
    recs = [AnnualRecord(fiscal_year=2025, net_income=1.0)]
    assert m.lynch_category(g(0.25), "Software", recs).display == "Fast Grower"
    assert m.lynch_category(g(0.11), "Software", recs).display == "Stalwart"
    assert m.lynch_category(g(0.03), "Software", recs).display == "Slow Grower"
    assert m.lynch_category(g(0.30), "Auto Manufacturers", recs).display == "Cyclical"
    loss = [AnnualRecord(fiscal_year=2025, net_income=5.0), AnnualRecord(fiscal_year=2024, net_income=-3.0)]
    assert m.lynch_category(g(0.30), "Software", loss).display == "Turnaround"


def test_every_metric_carries_source_and_period():
    for key, v in compute_metrics(snapshot()).items():
        assert v.source and v.period and v.formula, key
