"""Loads the curated corpus file."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

CORPUS_PATH = Path(__file__).resolve().parents[2] / "corpus" / "finlens_corpus.json"


@dataclass(frozen=True)
class Chunk:
    id: str
    lens: str
    book: str
    title: str
    metric_focus: str
    baseline: str
    source_text: str
    display_text: str
    softened: bool

    @property
    def embed_text(self) -> str:
        return f"{self.title}. {self.metric_focus}. Baseline: {self.baseline}. {self.display_text}"

    @property
    def label(self) -> str:
        return f"Corpus note · summary of {self.book}"


@lru_cache(maxsize=1)
def load_chunks(path: str = str(CORPUS_PATH)) -> tuple[Chunk, ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return tuple(Chunk(**{k: c[k] for k in Chunk.__dataclass_fields__}) for c in data["chunks"])
