from app.frameworks import LENSES
from app.rag.retriever import LocalRetriever


def test_every_metric_query_finds_its_expected_note_in_top_two():
    r = LocalRetriever()
    for lens in LENSES.values():
        for row in lens.rows:
            ids = [c.id for c, _ in r.retrieve(row.query, lens.id, k=2)]
            assert row.expected_chunk in ids, (row.key, ids)


def test_retrieval_is_filtered_by_lens():
    r = LocalRetriever()
    assert all(c.lens == "graham" for c, _ in r.retrieve("return on capital employed", "graham", k=3))
