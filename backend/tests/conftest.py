import os
import sys
import tempfile
from pathlib import Path

# Isolated SQLite DB, no tokens, local retriever. Must run before app imports.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["FINLENS_ACCESS_TOKEN"] = ""
os.environ["FINLENS_REVIEWER_TOKEN"] = ""
os.environ["QDRANT_URL"] = ""
os.environ["FINLENS_REVIEW_SAMPLE_RATE"] = "1.0"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
