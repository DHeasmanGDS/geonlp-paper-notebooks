"""Figure-generation helpers for the paper notebooks.

Each function returns a matplotlib Figure (or networkx graph in the
case of build_cooccurrence_network) and also writes PNG + SVG to
`figures/` for inclusion in the manuscript.

Style choices:
- Single-column figures default to (5, 3.5) inches at 300 dpi
- Two-column figures default to (7, 5) inches at 300 dpi
- All axis labels use sans-serif at 9pt to match common journal styles
- Colour palettes are colour-blind safe by default
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


# ---------------------------------------------------------------------------
# Output paths
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parent.parent
FIGURE_DIR = _REPO_ROOT / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


def save_figure(fig: plt.Figure, name: str, *, dpi: int = 300) -> dict:
    """Save a matplotlib Figure as both PNG (for paper PDF) and SVG (for
    archival / re-editing). Returns the file paths written.

    `name` is a stem like "figure_3_snippet_distribution"; we add the
    extensions automatically.
    """
    png_path = FIGURE_DIR / f"{name}.png"
    svg_path = FIGURE_DIR / f"{name}.svg"
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight", facecolor="white")
    fig.savefig(svg_path,           bbox_inches="tight", facecolor="white")
    return {"png": str(png_path), "svg": str(svg_path)}


# ---------------------------------------------------------------------------
# Figure 3 — Distribution of snippet counts across top-50 terms
# ---------------------------------------------------------------------------

def figure_snippet_distribution(df: pd.DataFrame,
                                *,
                                top_n: int = 50,
                                title: str | None = None) -> plt.Figure:
    """Bar chart of snippet counts for the top-N terms, log-scale y-axis.

    Expects `df` to have columns: `term`, `snippets`.
    """
    df = df.head(top_n).copy()

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(range(len(df)), df["snippets"], color="#3a7bd5", edgecolor="white",
           linewidth=0.5)
    ax.set_yscale("log")
    ax.set_xticks(range(len(df)))
    ax.set_xticklabels(df["term"], rotation=70, fontsize=7,
                       ha="right", rotation_mode="anchor")
    ax.set_ylabel("Snippet count (log scale)", fontsize=9)
    ax.set_xlabel("Seed term (ranked by frequency)", fontsize=9)
    if title:
        ax.set_title(title, fontsize=10)
    ax.grid(axis="y", alpha=0.3, linestyle="--", linewidth=0.5)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 4 — Co-occurrence network for a seed term
# ---------------------------------------------------------------------------

def build_cooccurrence_network(engine: Engine,
                               snapshot_date: str,
                               root_term: str,
                               *,
                               depth: int = 3,
                               top_k_per_node: int = 6) -> nx.Graph:
    """Build the depth-limited co-occurrence network rooted at `root_term`.

    Replicates the same recursive top-PMI expansion used in the live
    portal's /network page, but builds a static networkx graph rather
    than a vis-network JS payload.

    Parameters
    ----------
    engine : SQLAlchemy engine
    snapshot_date : str (e.g. "2026-05-18")
    root_term : the anchor node (lowercased internally)
    depth : recursion depth from root. depth=3 matches Figure 4 caption.
    top_k_per_node : how many partners per node to retain (by PMI).
    """
    import math

    G = nx.Graph()
    root = root_term.lower().strip()
    G.add_node(root, depth=0)

    def _partners(anchor: str) -> list[tuple[str, float, int]]:
        """Return [(partner, pmi_bits, count), ...] sorted by PMI desc."""
        sql = text("""
            SELECT tc.word_2 AS partner,
                   tc.prob_w1w2 AS prob_w1w2,
                   tc.count AS count,
                   cnt1.probability AS prob_w1,
                   cnt2.probability AS prob_w2
            FROM term_cooccurrence tc
            LEFT JOIN term_counts cnt1 ON cnt1.word = tc.word_1
                                        AND cnt1.mining_max_acquired = tc.mining_max_acquired
            LEFT JOIN term_counts cnt2 ON cnt2.word = tc.word_2
                                        AND cnt2.mining_max_acquired = tc.mining_max_acquired
            WHERE tc.word_1 = :anchor
              AND tc.mining_max_acquired = :mining_max_acquired
            ORDER BY tc.count DESC
            LIMIT 60
        """)
        with engine.connect() as conn:
            df = pd.read_sql(sql, conn, params={
                "anchor": anchor,
                "mining_max_acquired": snapshot_date,
            })

        rows = []
        for _, r in df.iterrows():
            try:
                joint = float(r["prob_w1w2"])
                p1 = float(r["prob_w1"])
                p2 = float(r["prob_w2"])
                if joint > 0 and p1 > 0 and p2 > 0:
                    pmi = math.log2(joint / (p1 * p2))
                    rows.append((r["partner"], pmi, int(r["count"])))
            except (TypeError, ValueError):
                continue
        return sorted(rows, key=lambda x: x[1], reverse=True)[:top_k_per_node]

    # BFS expansion to the requested depth
    frontier = [(root, 0)]
    visited = {root}
    while frontier:
        next_frontier = []
        for node, d in frontier:
            if d >= depth:
                continue
            for partner, pmi, count in _partners(node):
                if partner not in G:
                    G.add_node(partner, depth=d + 1)
                G.add_edge(node, partner, pmi=pmi, count=count)
                if partner not in visited:
                    visited.add(partner)
                    next_frontier.append((partner, d + 1))
        frontier = next_frontier

    return G


def figure_cooccurrence_network(G: nx.Graph,
                                *,
                                root_term: str,
                                node_freq: dict | None = None) -> plt.Figure:
    """Render the co-occurrence graph for Figure 4.

    Node size proportional to term frequency (if `node_freq` supplied,
    a dict of {term: snippet_count}); edge thickness proportional to PMI.
    """
    fig, ax = plt.subplots(figsize=(8, 7))

    # Layout: spring layout with root pinned at centre.
    pos = nx.spring_layout(G, k=0.6, iterations=80, seed=42)

    # Edge weights scaled to a visible range
    edges = list(G.edges(data=True))
    weights = [d.get("pmi", 0) for _, _, d in edges]
    if weights:
        wmin, wmax = min(weights), max(weights)
        wrange = wmax - wmin if wmax > wmin else 1
        widths = [0.5 + 3.0 * (w - wmin) / wrange for w in weights]
    else:
        widths = [1.0] * len(edges)

    nx.draw_networkx_edges(G, pos, width=widths, edge_color="#888888",
                           alpha=0.6, ax=ax)

    # Node sizes scaled by snippet count if available
    if node_freq:
        sizes = [50 + 350 * (node_freq.get(n, 1) / max(node_freq.values()))
                 for n in G.nodes()]
    else:
        sizes = [100] * G.number_of_nodes()
    colours = ["#d64545" if n == root_term.lower() else "#3a7bd5"
               for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_size=sizes, node_color=colours,
                           edgecolors="white", linewidths=1.0, ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=8, font_family="sans-serif",
                            ax=ax)

    ax.set_axis_off()
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 5 — Word cloud of top-50 partners by raw count
# ---------------------------------------------------------------------------

def figure_wordcloud(partner_counts: dict[str, int],
                     *,
                     max_words: int = 50,
                     background: str = "white",
                     scale: int = 1) -> plt.Figure:
    """Render a word cloud of partner-term raw counts.

    Expects a dict {partner_term: snippet_count}. `scale` multiplies the
    rendering resolution only — wordcloud computes placement on the
    width x height canvas and then draws at scale x, so the layout is
    identical at every scale. Pair scale=2 with save_figure(dpi=600) for
    publication output (>= 500 dpi at 90 mm single column).
    """
    from wordcloud import WordCloud  # imported lazily to keep top-level cheap

    wc = WordCloud(
        background_color=background,
        max_words=max_words,
        width=1400,
        height=900,
        scale=scale,
        colormap="viridis",
        prefer_horizontal=0.9,
        relative_scaling=0.4,
        random_state=42,  # deterministic layout for reproducibility
    ).generate_from_frequencies(partner_counts)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.imshow(wc, interpolation="bilinear")
    ax.set_axis_off()
    fig.tight_layout()
    return fig


def export_publication_png(src_name: str, dst_name: str, *,
                           aspect: float = 1.6,
                           dpi: int = 600,
                           margin_frac: float = 0.01) -> str:
    """Turn a saved figure PNG into the journal-upload file: trim the
    matplotlib margins to the drawn content, add a small uniform white
    margin, and pad symmetrically to the target aspect ratio (the
    manuscript's figure frame is 8:5). Writes `dpi` into the PNG metadata
    so automated artwork checks read the intended print resolution.

    Both names are stems under figures/ ("figure_5_wordcloud_porphyry").
    Returns the path written. Fully deterministic for a deterministic input.
    """
    from PIL import Image, ImageChops

    src = FIGURE_DIR / f"{src_name}.png"
    dst = FIGURE_DIR / f"{dst_name}.png"

    img = Image.open(src).convert("RGB")
    white = Image.new("RGB", img.size, (255, 255, 255))
    bbox = ImageChops.difference(img, white).getbbox()
    if bbox:
        img = img.crop(bbox)

    margin = round(max(img.size) * margin_frac)
    w, h = img.width + 2 * margin, img.height + 2 * margin
    target_w = max(w, round(h * aspect))
    target_h = max(h, round(target_w / aspect))
    canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    canvas.paste(img, ((target_w - img.width) // 2, (target_h - img.height) // 2))
    canvas.save(dst, dpi=(dpi, dpi))
    return str(dst)


def figure_snippet_distribution_msc_anchor(df_top: pd.DataFrame,
                                           anchor_term: str,
                                           anchor_count: int) -> plt.Figure:
    """Figure 3 as published: top-N MSc-curated terms (blue), a visual gap,
    and a long-tail anchor bar (orange), log-scale y.

    Mirrors the layout of the portal-side generator that produced the
    manuscript figure, driven from live data instead of hardcoded values.
    Expects df_top with columns `term`, `snippets`, sorted descending.
    """
    terms = df_top["term"].tolist()
    counts = df_top["snippets"].tolist()
    n_top = len(terms)
    gap = 4
    anchor_x = n_top + gap

    fig, ax = plt.subplots(figsize=(9.0, 4.5))
    ax.bar(range(n_top), counts, color="#3a6ea5", edgecolor="white",
           linewidth=0.6, label="Top-50 most-returned terms (MSc-curated subset)")
    ax.bar([anchor_x], [anchor_count], color="#c66a3a", edgecolor="white",
           linewidth=0.6, label=f"Long-tail anchor ({anchor_term})")
    for x in (n_top + 1, n_top + 2, n_top + 3):
        ax.plot(x, 10 ** 4.5, marker="o", color="#999999", markersize=2)
    ax.annotate("long tail\n(intermediate ranks omitted)",
                xy=(n_top + gap / 2, 10 ** 4.0), ha="center", va="center",
                fontsize=7, color="#666666", style="italic")
    ax.set_yscale("log")
    ax.set_xticks(list(range(n_top)) + [anchor_x])
    ax.set_xticklabels(terms + [anchor_term], rotation=65, fontsize=7,
                       ha="right", rotation_mode="anchor")
    ax.set_xlim(-0.6, anchor_x + 0.6)
    ax.set_ylim(5e2, 5e7)
    ax.set_ylabel("Snippet count (log scale)", fontsize=10)
    ax.set_xlabel("Seed term (ranked by frequency)", fontsize=10)
    ax.grid(axis="y", which="major", alpha=0.30, linestyle="--", linewidth=0.5)
    ax.grid(axis="y", which="minor", alpha=0.15, linestyle=":", linewidth=0.4)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    fig.tight_layout()
    return fig
