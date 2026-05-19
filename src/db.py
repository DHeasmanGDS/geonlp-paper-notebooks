"""Database connection helper for the paper notebooks.

Reads PostgreSQL credentials from a .env file in the repo root and
returns a SQLAlchemy engine. Mirrors the convention used by
geo-nlp-portal/services/database.py::get_database_engine() so that
the same .env can be reused if convenient.

Usage from a notebook:

    from src.db import get_engine, get_snapshot_filter

    engine = get_engine()
    snapshot = get_snapshot_filter()  # e.g. {"mining_max_acquired": "2026-05-18"}

    with engine.connect() as conn:
        df = pd.read_sql("SELECT * FROM term_counts LIMIT 10", conn)
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


# Look for .env in the repo root (one level up from src/).
_REPO_ROOT = Path(__file__).resolve().parent.parent
_DOTENV_PATH = _REPO_ROOT / ".env"

if _DOTENV_PATH.exists():
    load_dotenv(_DOTENV_PATH)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine to the geo-nlp-portal database."""
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT", "5432")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    name = os.getenv("DB_NAME")

    missing = [k for k, v in {"DB_HOST": host, "DB_USER": user,
                              "DB_PASSWORD": password, "DB_NAME": name}.items()
               if not v]
    if missing:
        raise RuntimeError(
            f"Missing required env vars: {', '.join(missing)}. "
            f"Copy .env.example to .env and fill in the values."
        )

    url = f"postgresql://{user}:{password}@{host}:{port}/{name}"
    return create_engine(url, pool_pre_ping=True)


def get_snapshot_date() -> str | None:
    """Return the SNAPSHOT_MAX_ACQUIRED pin from .env, if set.

    If the env var is not set, returns None and callers can decide to
    use whatever the database currently holds (mixed-snapshot risk)
    or to look up the most-recent value with `latest_snapshot()` below.
    """
    return os.getenv("SNAPSHOT_MAX_ACQUIRED")


def latest_snapshot(engine: Engine | None = None) -> str | None:
    """Return the most-recent `mining_max_acquired` date in `term_counts`.

    Useful when SNAPSHOT_MAX_ACQUIRED isn't pinned and you want to
    target whatever the database considers its current snapshot.
    """
    from sqlalchemy import text  # local import to keep top-level cheap

    eng = engine or get_engine()
    with eng.connect() as conn:
        row = conn.execute(text(
            "SELECT MAX(mining_max_acquired) FROM term_counts"
        )).fetchone()
        return row[0].isoformat() if row and row[0] else None


def get_snapshot_filter() -> dict:
    """Return a {"mining_max_acquired": date} dict for query parameter binding.

    Resolves the snapshot date in this priority order:
      1. SNAPSHOT_MAX_ACQUIRED from .env (preferred — pinned & reproducible)
      2. Most-recent `mining_max_acquired` in the database (fallback)

    Notebooks should bind this into their SQL via:
        WHERE mining_max_acquired = :mining_max_acquired
    so that any future snapshot refresh doesn't silently change the
    paper's figures.
    """
    date = get_snapshot_date() or latest_snapshot()
    if not date:
        raise RuntimeError(
            "No SNAPSHOT_MAX_ACQUIRED set in .env and term_counts is "
            "empty — has the mining pipeline run yet?"
        )
    return {"mining_max_acquired": date}
