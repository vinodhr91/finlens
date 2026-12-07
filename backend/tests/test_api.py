from fastapi.testclient import TestClient

from app.main import app, get_provider
from tests.fixtures.synthetic import snapshot


class FakeProvider:
    def get(self, ticker, mode):
        s = snapshot(mode)
        s.ticker = ticker
        return s


app.dependency_overrides[get_provider] = lambda: FakeProvider()


def _client():
    return TestClient(app)


def test_audit_all_lenses_and_review_loop():
    with _client() as c:
        r = c.get("/api/audit/SYNTH?lens=all")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["disclaimer"].startswith("Educational analysis tool")
        assert [card["lens"] for card in body["cards"]] == ["graham", "dorsey", "lynch", "mukherjea"]
        assert body["audit_id"]

        q = c.get("/api/review/queue").json()
        assert q["pending"] >= 1  # sample rate is 1.0 in tests
        item = q["items"][0]
        assert item["formula"] and item["hits"]

        sub = {"review_item_id": item["id"], "reviewer": "tester", "math_check": "matches_filing",
               "retrieval_checks": {item["hits"][0]["chunk_id"]: "relevant"}, "wording_check": "neutral"}
        assert c.post("/api/review", json=sub).status_code == 200
        assert c.post("/api/review", json=sub).status_code == 404  # cannot review twice

        ev = c.get("/api/evals").json()
        assert ev["reviewed_count"] >= 1 and ev["human_agreement"] == 1.0


def test_single_lens():
    with _client() as c:
        body = c.get("/api/audit/SYNTH?lens=graham&mode=education").json()
        assert [card["lens"] for card in body["cards"]] == ["graham"]
        assert body["header"]["mode"] == "education"


def test_flag_creates_review_item():
    with _client() as c:
        aid = c.get("/api/audit/SYNTH").json()["audit_id"]
        r = c.post("/api/flag", json={"audit_id": aid, "metric_key": "pe", "note": "check EPS"})
        assert r.status_code == 200


def test_rejects_bad_ticker():
    with _client() as c:
        assert c.get("/api/audit/not a ticker!").status_code in (404, 422)
