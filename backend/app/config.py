"""Runtime settings. Read from environment variables only; no secrets in code."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader so local runs need no extra dependency."""
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _csv(name: str, default: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    sec_user_agent: str = field(default_factory=lambda: os.getenv("SEC_USER_AGENT", ""))
    fmp_api_key: str = field(default_factory=lambda: os.getenv("FMP_API_KEY", ""))
    finnhub_api_key: str = field(default_factory=lambda: os.getenv("FINNHUB_API_KEY", ""))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./finlens.db"))
    qdrant_url: str = field(default_factory=lambda: os.getenv("QDRANT_URL", ""))
    qdrant_api_key: str = field(default_factory=lambda: os.getenv("QDRANT_API_KEY", ""))
    qdrant_collection: str = field(default_factory=lambda: os.getenv("QDRANT_COLLECTION", "finlens-corpus"))
    embed_model: str = field(default_factory=lambda: os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5"))
    access_token: str = field(default_factory=lambda: os.getenv("FINLENS_ACCESS_TOKEN", ""))
    reviewer_token: str = field(default_factory=lambda: os.getenv("FINLENS_REVIEWER_TOKEN", ""))
    allowed_origins: list[str] = field(default_factory=lambda: _csv("FINLENS_ALLOWED_ORIGINS", "http://localhost:5173"))
    review_sample_rate: float = field(default_factory=lambda: float(os.getenv("FINLENS_REVIEW_SAMPLE_RATE", "0.25")))
    cache_ttl_seconds: int = field(default_factory=lambda: int(os.getenv("FINLENS_CACHE_TTL", "900")))
    education_lag_days: int = 90  # Jan 2025 SEBI circular: education content may not use prices < 3 months old


settings = Settings()

DISCLAIMER = (
    "Educational analysis tool based on public disclosures and financial ratios. "
    "Not a buy/sell recommendation under SEBI guidelines."
)
