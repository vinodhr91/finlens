"""Retrieval over the corpus.

QdrantRetriever: bge-small-en-v1.5 embeddings (fastembed) + Qdrant collection.
LocalRetriever: dependency-free TF-IDF cosine, used when Qdrant is not
configured or unreachable, and in CI. Both filter by lens so frameworks
never mix.
"""
from __future__ import annotations

import logging
import math
import re
from collections import Counter
from functools import lru_cache
from typing import Protocol

from ..config import settings
from .corpus import Chunk, load_chunks

log = logging.getLogger(__name__)

_STOP = set("a an the and or of to in on for with by is are be as at that this from its it than over per vs".split())


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP]


class Retriever(Protocol):
    backend: str

    def retrieve(self, query: str, lens: str, k: int = 2) -> list[tuple[Chunk, float]]: ...


class LocalRetriever:
    backend = "local-tfidf"

    def __init__(self, chunks: tuple[Chunk, ...] | None = None):
        self.chunks = chunks or load_chunks()
        docs = [Counter(_tokens(c.embed_text)) for c in self.chunks]
        n = len(docs)
        df = Counter(t for d in docs for t in d)
        self.idf = {t: math.log((1 + n) / (1 + f)) + 1 for t, f in df.items()}
        self.vecs = [self._vec(d) for d in docs]

    def _vec(self, counts: Counter) -> dict[str, float]:
        v = {t: c * self.idf.get(t, 1.0) for t, c in counts.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def retrieve(self, query: str, lens: str, k: int = 2) -> list[tuple[Chunk, float]]:
        q = self._vec(Counter(_tokens(query)))
        scored = []
        for chunk, vec in zip(self.chunks, self.vecs):
            if chunk.lens != lens:
                continue
            sim = sum(w * vec.get(t, 0.0) for t, w in q.items())
            scored.append((chunk, round(sim, 4)))
        scored.sort(key=lambda x: (-x[1], x[0].id))
        return scored[:k]


class QdrantRetriever:
    backend = "qdrant"

    def __init__(self):
        from fastembed import TextEmbedding
        from qdrant_client import QdrantClient

        self.client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=10)
        self.model = TextEmbedding(model_name=settings.embed_model)
        self.by_id = {c.id: c for c in load_chunks()}
        if not self.client.collection_exists(settings.qdrant_collection):
            raise RuntimeError(f"Qdrant collection '{settings.qdrant_collection}' not found; run scripts/ingest_corpus.py")

    def retrieve(self, query: str, lens: str, k: int = 2) -> list[tuple[Chunk, float]]:
        from qdrant_client import models

        vec = next(iter(self.model.query_embed(query)))
        res = self.client.query_points(
            collection_name=settings.qdrant_collection, query=vec.tolist(), limit=k,
            query_filter=models.Filter(must=[models.FieldCondition(key="lens", match=models.MatchValue(value=lens))]),
            with_payload=True,
        )
        out = []
        for p in res.points:
            chunk = self.by_id.get(p.payload.get("chunk_id"))
            if chunk:  # payload text is never shown; the reviewed local corpus file is the source of truth
                out.append((chunk, round(float(p.score), 4)))
        return out


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    if settings.qdrant_url:
        try:
            return QdrantRetriever()
        except Exception as exc:  # fall back rather than fail the audit
            log.warning("Qdrant unavailable, using local retriever: %s", exc)
    return LocalRetriever()
