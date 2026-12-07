import json

import pytest

from app.audit import build_audit
from app.compliance import FORBIDDEN_KEYS, find_banned_terms, scan_payload
from app.frameworks import LENSES
from app.models import AuditResponse
from app.rag.corpus import load_chunks
from app.rag.retriever import LocalRetriever
from tests.fixtures.synthetic import snapshot


@pytest.mark.parametrize("lens", ["all", "graham", "dorsey", "lynch", "mukherjea"])
@pytest.mark.parametrize("mode", ["live", "education"])
def test_audit_response_has_no_banned_terms_or_fields(lens, mode):
    resp, _ = build_audit(snapshot(mode), lens, LocalRetriever())
    assert scan_payload(resp.model_dump(mode="json")) == []


def test_schema_has_no_forbidden_fields():
    schema = json.dumps(AuditResponse.model_json_schema()).lower()
    for key in FORBIDDEN_KEYS:
        assert f'"{key}"' not in schema, key


def test_scanner_catches_evaluative_words():
    assert find_banned_terms("This stock looks Undervalued, a strong buy")
    assert scan_payload({"rows": [{"label": "Meets Threshold"}]})
    assert scan_payload({"score": 8})


def test_scanner_ignores_substrings():
    assert find_banned_terms("shareholders' equity, passage, holding period") == []


def test_corpus_display_text_is_clean():
    for c in load_chunks():
        assert find_banned_terms(c.display_text) == [], c.id
        assert find_banned_terms(c.title + " " + c.baseline) == [], c.id


def test_softened_chunks_are_marked():
    for c in load_chunks():
        if find_banned_terms(c.source_text):
            assert c.softened, f"{c.id} source text needed softening but is not marked"


def test_lenses_stay_isolated():
    resp, _ = build_audit(snapshot(), "lynch", LocalRetriever())
    assert [c.lens for c in resp.cards] == ["lynch"]
    for row in resp.cards[0].rows:
        assert all(e.chunk_id.startswith("lynch-") for e in row.excerpts)


def test_baselines_come_from_lens_spec():
    resp, _ = build_audit(snapshot(), "all", LocalRetriever())
    for card in resp.cards:
        assert [r.baseline for r in card.rows] == [r.baseline for r in LENSES[card.lens].rows]
