"""Corpus-level statistics queries for the paper notebooks.

Each function returns a Pandas DataFrame or scalar pulled from the
production database, pinned to a single snapshot date.
"""

from __future__ import annotations

import math

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


# Average tokens per indexed article, pinned in the production config
# at services/mining_config.py. Re-stated here so notebooks don't need
# to import from the portal repo.
TOKENS_PER_DOCUMENT = 4326


def corpus_headline(engine: Engine, snapshot_date: str) -> dict:
    """Return abstract-level headline statistics for a fixed snapshot.

    Output keys:
      snapshot_max_acquired   the date these numbers were mined against
      total_docs              xDD article count at snapshot time (pinned)
      tokens_per_doc          token-per-document constant (4326)
      total_tokens            total_docs * tokens_per_doc
      mined_terms             count of distinct anchor terms in this snapshot
      total_snippets          sum of `count` in term_counts (this snapshot)
      mean_snippets_per_term  total_snippets / mined_terms
      total_partner_rows      row count in term_cooccurrence for this snapshot
    """
    sql = text("""
        SELECT
            MIN(mining_max_acquired)      AS snapshot_max_acquired,
            MIN(mining_total_docs)        AS total_docs,
            MIN(mining_tokens_per_doc)    AS tokens_per_doc,
            COUNT(*)                      AS mined_terms,
            SUM(count)                    AS total_snippets
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
    """)
    with engine.connect() as conn:
        row = conn.execute(sql, {"mining_max_acquired": snapshot_date}).fetchone()
        coc_row = conn.execute(text("""
            SELECT COUNT(*) FROM term_cooccurrence
            WHERE mining_max_acquired = :mining_max_acquired
        """), {"mining_max_acquired": snapshot_date}).fetchone()

    if not row or row.mined_terms == 0:
        return {"snapshot_max_acquired": snapshot_date,
                "mined_terms": 0, "total_snippets": 0,
                "total_partner_rows": 0}

    total_docs = int(row.total_docs or 0)
    tokens_per_doc = int(row.tokens_per_doc or TOKENS_PER_DOCUMENT)
    mined_terms = int(row.mined_terms or 0)
    total_snippets = int(row.total_snippets or 0)
    return {
        "snapshot_max_acquired": str(row.snapshot_max_acquired),
        "total_docs": total_docs,
        "tokens_per_doc": tokens_per_doc,
        "total_tokens": total_docs * tokens_per_doc,
        "mined_terms": mined_terms,
        "total_snippets": total_snippets,
        "mean_snippets_per_term": (
            total_snippets / mined_terms if mined_terms else 0
        ),
        "total_partner_rows": int(coc_row[0] or 0) if coc_row else 0,
    }


def representative_subset(engine: Engine, snapshot_date: str,
                          terms: list[str]) -> pd.DataFrame:
    """Pull snippet + token + top-partner stats for a named list of terms.

    This drives Table 3 in the paper — a curated cross-section across
    common (basalt, granite), thematic (volcanic arc, subduction zone),
    and rare (Quesnel Terrane) terms.

    Returns columns: term, snippets, total_tokens, top_partner.
    """
    # Snippet counts + computed token counts
    sql = text("""
        SELECT
            word AS term,
            count AS snippets,
            count::bigint * mining_tokens_per_doc AS total_tokens_approx
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
          AND word = ANY(:terms)
    """)
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={
            "mining_max_acquired": snapshot_date,
            "terms": [t.lower() for t in terms],
        })

    # Top co-occurring term (by raw count) per anchor
    top_sql = text("""
        SELECT DISTINCT ON (word_1) word_1, word_2, count
        FROM term_cooccurrence
        WHERE mining_max_acquired = :mining_max_acquired
          AND word_1 = ANY(:terms)
        ORDER BY word_1, count DESC
    """)
    with engine.connect() as conn:
        top = pd.read_sql(top_sql, conn, params={
            "mining_max_acquired": snapshot_date,
            "terms": [t.lower() for t in terms],
        })
    top = top.rename(columns={"word_1": "term", "word_2": "top_partner",
                              "count": "top_partner_count"})

    out = df.merge(top, on="term", how="left")

    # Preserve user-supplied term ordering for Table 3 presentation.
    ordering = {t.lower(): i for i, t in enumerate(terms)}
    out["_ord"] = out["term"].map(ordering)
    out = out.sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)
    return out


def estimate_total_tokens_in_corpus(engine: Engine, snapshot_date: str) -> int:
    """Estimate the total post-preprocessing token count across all mined terms.

    For each mined term, total_tokens ≈ snippet_count × tokens_per_doc.
    Summing across terms gives the corpus-wide token estimate quoted
    in the paper's headline numbers.
    """
    sql = text("""
        SELECT SUM(count) * MIN(mining_tokens_per_doc) AS total_tokens
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
    """)
    with engine.connect() as conn:
        row = conn.execute(sql, {"mining_max_acquired": snapshot_date}).fetchone()
        return int(row.total_tokens or 0)


def top_pmi_partners(engine: Engine, snapshot_date: str, anchor: str,
                     limit: int = 20) -> pd.DataFrame:
    """Return the top-N partners of `anchor` ranked by PMI.

    PMI here uses the same formulation as the production /statistics page:
    the stored `mutual_information` column (which is the weighted PMI
    contribution in mixed log10/log2 units) is corrected to bits by the
    same constant the live app uses (* ln(10) / prob_w1w2). For paper
    presentation we'd ideally regenerate fully consistent PMI from raw
    probabilities at notebook time, which this function also returns
    for verification.
    """
    sql = text("""
        SELECT
            tc.word_2                AS partner,
            tc.count                 AS count,
            tc.prob_w1w2             AS prob_w1w2,
            tc.mutual_information    AS mi_stored,
            tc.entropy_w1w2          AS joint_entropy_stored,
            cnt1.probability         AS prob_w1,
            cnt2.probability         AS prob_w2
        FROM term_cooccurrence tc
        LEFT JOIN term_counts cnt1 ON cnt1.word = tc.word_1
                                    AND cnt1.mining_max_acquired = tc.mining_max_acquired
        LEFT JOIN term_counts cnt2 ON cnt2.word = tc.word_2
                                    AND cnt2.mining_max_acquired = tc.mining_max_acquired
        WHERE tc.word_1 = :anchor
          AND tc.mining_max_acquired = :mining_max_acquired
        ORDER BY tc.count DESC
        LIMIT 200
    """)
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={
            "anchor": anchor.lower(),
            "mining_max_acquired": snapshot_date,
        })

    if df.empty:
        return df

    # Recompute PMI cleanly from raw probabilities. This is the
    # information-theoretic formula in §2.2 of the paper:
    #     PMI(w1, w2) = log2( p(w1, w2) / (p(w1) * p(w2)) )
    def _pmi(row):
        try:
            joint = float(row["prob_w1w2"])
            p1 = float(row["prob_w1"])
            p2 = float(row["prob_w2"])
            if joint > 0 and p1 > 0 and p2 > 0:
                return math.log2(joint / (p1 * p2))
        except (TypeError, ValueError):
            pass
        return None

    df["pmi_bits"] = df.apply(_pmi, axis=1)

    # Sort by PMI (descending) and take the top-N.
    df = df.dropna(subset=["pmi_bits"]).sort_values("pmi_bits", ascending=False)
    return df.head(limit).reset_index(drop=True)


def snippet_count_distribution(engine: Engine, snapshot_date: str,
                               top_n: int = 50) -> pd.DataFrame:
    """Return the top-N terms by snippet count for the Zipf-style figure.

    Drives Figure 3 in the paper.
    """
    sql = text("""
        SELECT word AS term, count AS snippets
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
        ORDER BY count DESC
        LIMIT :limit
    """)
    with engine.connect() as conn:
        return pd.read_sql(sql, conn, params={
            "mining_max_acquired": snapshot_date,
            "limit": top_n,
        })


def all_seed_terms(engine: Engine, snapshot_date: str) -> pd.DataFrame:
    """Return the full seed-term list with snippet counts.

    Drives the Supplementary Material listing of every term mined.
    """
    sql = text("""
        SELECT word AS term, count AS snippets, probability
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
        ORDER BY word
    """)
    with engine.connect() as conn:
        return pd.read_sql(sql, conn, params={
            "mining_max_acquired": snapshot_date,
        })


def corpus_headline_for_cohort(engine: Engine, snapshot_date: str,
                               terms: list[str]) -> dict:
    """Headline statistics restricted to the paper's submission cohort.

    The manuscript reports the corpus as of its 2026-08-15 cutoff: the
    38,311 terms flagged `in_2026_05_18_snapshot == yes` in Supplementary
    Material S1 (data/supplementary_s1_seed_terms.csv). Per-term rows are
    frozen at mining time under the snapshot pin, so mining that continued
    after the cutoff extends the corpus without altering this cohort --
    restricting the aggregate to the S1 term list reproduces the published
    headline numbers exactly, whenever it is run.
    """
    sql = text("""
        SELECT
            MIN(mining_max_acquired)   AS snapshot_max_acquired,
            MIN(mining_total_docs)     AS total_docs,
            MIN(mining_tokens_per_doc) AS tokens_per_doc,
            COUNT(*)                   AS mined_terms,
            SUM(count)                 AS total_snippets
        FROM term_counts
        WHERE mining_max_acquired = :mining_max_acquired
          AND word = ANY(:terms)
    """)
    lowered = [t.lower() for t in terms]
    with engine.connect() as conn:
        row = conn.execute(sql, {"mining_max_acquired": snapshot_date,
                                 "terms": lowered}).fetchone()
        coc = conn.execute(text("""
            SELECT COUNT(*) FROM term_cooccurrence
            WHERE mining_max_acquired = :mining_max_acquired
              AND word_1 = ANY(:terms)
        """), {"mining_max_acquired": snapshot_date,
               "terms": lowered}).fetchone()
    total_docs = int(row.total_docs or 0)
    tokens_per_doc = int(row.tokens_per_doc or TOKENS_PER_DOCUMENT)
    total_snippets = int(row.total_snippets or 0)
    return {
        "snapshot_max_acquired": str(row.snapshot_max_acquired),
        "total_docs": total_docs,
        "tokens_per_doc": tokens_per_doc,
        "total_tokens": total_docs * tokens_per_doc,
        "mined_terms": int(row.mined_terms or 0),
        "total_snippets": total_snippets,
        "estimated_corpus_tokens": total_snippets * tokens_per_doc,
        "total_partner_rows": int(coc[0] or 0) if coc else 0,
    }
