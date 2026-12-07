"""FinLens eval suite. Runs offline (no network) so it can gate CI.

  python -m evals.run_evals            # print report, exit 1 on failure
  python -m evals.run_evals --save     # also store the run in the database (eval dashboard)

Suites
  math       : app metrics vs hand-derived values (evals/golden_metrics.json) plus
               reviewer-confirmed cases from the human review queue.
  retrieval  : hit@2 for every metric query vs its expected corpus note, plus
               reviewer-labelled relevant chunks.
  compliance : banned-term and forbidden-field scan over audit responses for
               every lens and data mode, and over the corpus display text.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.audit import build_audit, compute_metrics  # noqa: E402
from app.compliance import find_banned_terms, scan_payload  # noqa: E402
from app.frameworks import LENSES  # noqa: E402
from app.rag.corpus import load_chunks  # noqa: E402
from app.rag.retriever import LocalRetriever, get_retriever  # noqa: E402
from app.providers.synthetic import snapshot  # noqa: E402

RETRIEVAL_MIN = 0.9


def math_suite(db=None) -> dict:
    golden = json.loads((ROOT / "evals" / "golden_metrics.json").read_text())
    values = compute_metrics(snapshot())
    tol = golden["tolerance_rel"]
    fails, total = [], 0
    for c in golden["cases"]:
        total += 1
        got = values[c["metric_key"]].value
        if got is None or abs(got - c["expected"]) > max(abs(c["expected"]) * tol, 1e-9):
            fails.append(f"seed {c['metric_key']}: got {got}, expected {c['expected']}")
    if db is not None:
        from app.db import repo
        for c in repo.golden_cases(db, "math"):
            total += 1
            if "app_value" in c:  # reviewer said the app's number did not match the filing
                fails.append(f"{c['ticker']} {c['metric_key']}: app {c['app_value']}, filing {c['expected']} ({c['period']})")
    return {"correct": total - len(fails), "total": total, "failures": fails}


def retrieval_suite(db=None, retriever=None) -> dict:
    r = retriever or LocalRetriever()
    cases = [(lens.id, row.key, row.query, [row.expected_chunk]) for lens in LENSES.values() for row in lens.rows]
    if db is not None:
        from app.db import repo
        cases += [(c["lens"], c["metric_key"], c["query"], c["relevant_chunks"]) for c in repo.golden_cases(db, "retrieval")]
    hits, misses = 0, []
    for lens, key, query, expected in cases:
        got = [c.id for c, _ in r.retrieve(query, lens, k=2)]
        if set(expected) & set(got):
            hits += 1
        else:
            misses.append(f"{lens}/{key}: expected {expected}, got {got}")
    return {"hits": hits, "total": len(cases), "failures": misses, "backend": r.backend}


def compliance_suite() -> dict:
    violations = []
    for mode in ("live", "education"):
        for lens in ("all", "graham", "dorsey", "lynch", "mukherjea"):
            resp, _ = build_audit(snapshot(mode), lens, LocalRetriever())
            violations += [f"{lens}/{mode} {v}" for v in scan_payload(resp.model_dump(mode="json"))]
    for c in load_chunks():
        violations += [f"corpus {c.id}: '{t}'" for t in find_banned_terms(c.display_text)]
    return {"hits": len(violations), "failures": violations}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true", help="store the run in DATABASE_URL")
    ap.add_argument("--qdrant", action="store_true", help="evaluate the configured Qdrant retriever too")
    args = ap.parse_args()

    db = None
    if args.save:
        from app.db.database import SessionLocal, init_db
        init_db()
        db = SessionLocal()

    math = math_suite(db)
    retrieval = retrieval_suite(db, get_retriever() if args.qdrant else None)
    comp = compliance_suite()
    agreement, reviewed = (None, 0)
    if db is not None:
        from app.db import repo
        agreement, reviewed = repo.human_agreement(db)

    print(f"Math       {math['correct']}/{math['total']}")
    print(f"Retrieval  {retrieval['hits']}/{retrieval['total']} hit@2 ({retrieval['backend']})")
    print(f"Compliance {comp['hits']} hits")
    print(f"Human      {'n/a' if agreement is None else f'{agreement:.0%}'} agreement over {reviewed} reviews")
    for name, suite in (("math", math), ("retrieval", retrieval), ("compliance", comp)):
        for f in suite["failures"]:
            print(f"  FAIL [{name}] {f}")

    if db is not None:
        from app.db import repo
        run_id = repo.save_eval_run(
            db, commit_sha=os.getenv("GITHUB_SHA", "")[:12] or None,
            math_correct=math["correct"], math_total=math["total"],
            retrieval_hits=retrieval["hits"], retrieval_total=retrieval["total"],
            compliance_hits=comp["hits"], human_agreement=agreement, reviewed_count=reviewed,
            details={"failures": {"math": math["failures"], "retrieval": retrieval["failures"], "compliance": comp["failures"]},
                     "retrieval_backend": retrieval["backend"]})
        print(f"Saved eval run {run_id}")

    ok = math["correct"] == math["total"] and comp["hits"] == 0 and retrieval["hits"] >= RETRIEVAL_MIN * retrieval["total"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
