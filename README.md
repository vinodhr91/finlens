# FinLens

**Audit Like Legends. Invest With Clarity.** A private, gated demo that shows a US stock's reported ratios beside the reference baselines of four investing books: Graham, Dorsey, Lynch and Mukherjea.

> Educational analysis tool based on public disclosures and financial ratios. Not a buy/sell recommendation under SEBI guidelines.

FinLens describes and never recommends. It has no scores, ratings, verdicts, status labels or cross-framework synthesis. Every ratio is computed in Python, and every explanation comes from a curated, human-reviewed corpus.

## Architecture

```
React + Tailwind (Vercel)  ──►  FastAPI (Render)
                                  ├─ yfinance ............ price, sector, shares
                                  ├─ SEC EDGAR XBRL ...... 10+ years of 10-K figures (free, no key)
                                  ├─ app/metrics.py ...... deterministic ratio math
                                  ├─ Qdrant + bge-small .. corpus retrieval (local TF-IDF fallback)
                                  ├─ compliance guard .... blocks any response with banned wording
                                  └─ Postgres (Supabase) . cache, audit logs, review queue, eval runs
```

| Path | What it holds |
|---|---|
| `backend/app/metrics.py` | Every ratio as a pure function returning value, formula, inputs, period and source |
| `backend/app/frameworks.py` | The four lenses: metrics, book baselines, retrieval queries |
| `backend/corpus/finlens_corpus.json` | The curated corpus (12 notes). `display_text` is what the UI shows |
| `backend/app/compliance.py` | Banned vocabulary and forbidden-field scan |
| `backend/app/db/` | SQLAlchemy tables, repo helpers, `schema.sql` for Supabase |
| `backend/evals/` | Golden values and the eval runner |
| `frontend/src/pages/` | Landing, Results, Compliance, Review queue, Eval dashboard |

## Run locally (Windows, PowerShell)

Needs Python 3.10+ and Node 20+.

```powershell
# backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then set SEC_USER_AGENT to your name and email
uvicorn app.main:app --reload --port 8000

# frontend (second terminal)
cd frontend
npm install
copy .env.example .env
npm run dev                 # http://localhost:5173
```

No internet, or want a quick look? Start the backend with `$env:FINLENS_PROVIDER="synthetic"` and audit the fictional ticker `SYNTH`.

## Tests and evals

```powershell
cd backend
pytest -q                              # metric math, SEC parsing, API, compliance
python -m evals.run_evals              # math, retrieval and compliance suites (offline)
python -m evals.run_evals --save       # also store the run for the eval dashboard
cd ..\frontend; npm run lint:copy      # banned words in UI copy
```

CI (`.github/workflows/ci.yml`) runs all of these on every push.

## Human in the loop

1. Every audit is logged with its inputs, Python outputs and retrieved notes.
2. Metrics with missing years, a sample of the rest (`FINLENS_REVIEW_SAMPLE_RATE`) and anything a visitor flags go to **/review**.
3. A reviewer checks the math against the filing, rates each retrieved note's relevance and checks the wording.
4. Confirmed values and relevant notes become golden cases. Mismatches show as open failures on **/evals** until fixed.

## Set up the cloud pieces (all free tiers)

1. **Supabase**: create a project, open Project Settings > Database, copy the pooler connection string into `DATABASE_URL`. The API creates its tables on startup, or paste `backend/app/db/schema.sql` into the SQL editor.
2. **Qdrant Cloud**: create a free cluster, set `QDRANT_URL` and `QDRANT_API_KEY`, then run `python scripts/ingest_corpus.py`. Without Qdrant, the built-in local retriever is used.
3. **Render** (API): New > Blueprint, point it at this repo (`render.yaml`), and fill in the env vars. The embedding model is too large for Vercel's serverless functions, which is why the API runs on Render.
4. **Vercel** (frontend): import the repo, set the root directory to `frontend` and `VITE_API_URL` to the Render URL. Add the Vercel URL to `FINLENS_ALLOWED_ORIGINS` on Render.
5. Set `FINLENS_ACCESS_TOKEN` (demo visitors) and `FINLENS_REVIEWER_TOKEN` (review and eval pages).

**Data on cloud hosts.** Yahoo and SEC often refuse requests from shared cloud servers such as Render's free tier. Add a free `FINNHUB_API_KEY` (live prices, any US ticker) and/or `FMP_API_KEY` (prices, price history and 5 years of statements for a limited symbol list) on Render, and the API falls back to them automatically. The source line under each number shows which provider supplied it.

Keys go in `.env` files and dashboard settings only. `.env` is git-ignored.

## Assumptions to check

- **Lynch category bands**: the corpus gives Stalwart 10–12% and Fast Grower 20–25%+. To cover every value, the app uses under 10% for Slow Grower, 10–20% for Stalwart and 20% or more for Fast Grower, after an industry check (Cyclical) and a recent-loss check (Turnaround). Asset Plays are not assigned. See `metrics.lynch_category`.
- **Debt** is the sum of long-term debt (current and noncurrent), commercial paper and short-term borrowings from XBRL. A company that reports none shows "Not available" rather than zero.
- **P/E** uses Yahoo's trailing-12-month EPS when available, otherwise the latest 10-K diluted EPS. The period line says which.
- **Corpus wording**: four notes were softened or condensed for display (`softened: true`). The original text is kept in `source_text`.
- **Education mode** uses the last close at least 90 days old, following SEBI's January 2025 circular on price data in educational content.
- yfinance is an unofficial Yahoo wrapper. It's fine for a private demo but not licensed for commercial use.
