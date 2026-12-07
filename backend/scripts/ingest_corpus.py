"""Embed the curated corpus with BAAI/bge-small-en-v1.5 and load it into Qdrant.

  cd backend && python scripts/ingest_corpus.py          # uses QDRANT_URL / QDRANT_API_KEY from .env
  python scripts/ingest_corpus.py --recreate             # drop and rebuild the collection

Point ids are stable (derived from chunk ids) so re-running updates in place.
"""
from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.rag.corpus import load_chunks  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recreate", action="store_true")
    args = ap.parse_args()
    if not settings.qdrant_url:
        print("QDRANT_URL is not set in backend/.env")
        return 1

    from fastembed import TextEmbedding
    from qdrant_client import QdrantClient, models

    chunks = load_chunks()
    model = TextEmbedding(model_name=settings.embed_model)
    vectors = [v.tolist() for v in model.passage_embed([c.embed_text for c in chunks])]
    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
    name = settings.qdrant_collection
    if args.recreate and client.collection_exists(name):
        client.delete_collection(name)
    if not client.collection_exists(name):
        client.create_collection(name, vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE))
        client.create_payload_index(name, field_name="lens", field_schema=models.PayloadSchemaType.KEYWORD)
    client.upsert(name, points=[
        models.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"finlens/{c.id}")), vector=vec,
                           payload={"chunk_id": c.id, "lens": c.lens, "book": c.book, "title": c.title})
        for c, vec in zip(chunks, vectors)])
    print(f"Upserted {len(chunks)} chunks into '{name}' ({settings.embed_model}, dim {len(vectors[0])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
