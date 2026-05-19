# Figure source files (editable)

Two diagrams are conceptual rather than data-driven and therefore are produced manually:

- `figure_1_pipeline.drawio` — Pipeline architecture (xDD → harvest → preprocess → DB → consumers)
- `figure_2_schema.drawio` — Simplified PostgreSQL schema

The other figures (3, 4, 5) are generated programmatically by `../03_figures.ipynb`.

## Editing

These files are [draw.io](https://app.diagrams.net/) (a.k.a. diagrams.net) XML. Either:

- **Online**: open https://app.diagrams.net/, *File → Open from… → Device*, and select the `.drawio` file.
- **Desktop**: install [draw.io Desktop](https://github.com/jgraph/drawio-desktop/releases) and double-click the file.
- **VS Code**: install the [Draw.io Integration](https://marketplace.visualstudio.com/items?itemName=hediet.vscode-drawio) extension; the file opens directly in the editor with a visual canvas.

## Exporting to the manuscript

After editing in draw.io:

1. **For the manuscript PDF**: *File → Export As → PNG…* → 300 DPI → save to `../figure_1_pipeline.png` (or 2). Use *Crop* = checked.
2. **For archival / future editing**: *File → Export As → SVG…* → save to `../figure_1_pipeline.svg` (or 2).
3. **Keep the `.drawio` file under version control** so the editable source is reproducible alongside the rendered output.

## Design notes

### Figure 1 — Pipeline architecture
- **Solid arrows** = implemented data flow in this paper
- **Dashed arrows** = future extensions (full-text linking, embeddings, knowledge-graph export) — included to show the architecture is extensible without claiming work not done
- The four DB tables are shown inline inside the PostgreSQL container (rather than as separate boxes) to keep the diagram from getting wide
- Colour palette is the draw.io default "Material-light" — colour-blind friendly and prints cleanly in greyscale

### Figure 2 — PostgreSQL schema
- Three of the four tables (`processed_terms`, `term_counts`, `term_cooccurrence`) are inter-related via FK; `term_requests` is independent (it's the user-request queue)
- The hash-partitioning of `term_cooccurrence` across 32 partitions is noted in the title rather than expanded — it's an implementation detail, not a logical-schema detail
- Stored procedures are listed inline as an annotation, not modelled as objects (they have no schema-level identity in Postgres in the way tables do)
- The per-row snapshot-provenance columns (`mining_max_acquired`, `mining_total_docs`, `mining_tokens_per_doc`) are shown in `term_counts` because that's where the methodological contribution lives

## When to redraw vs edit

If you need to change a column name or add a table, **edit the `.drawio` file in place** and re-export. If you need to fundamentally rearrange the architecture (e.g., add a separate processing layer for embeddings), it's faster to start a fresh `.drawio` and copy useful shape definitions across — the XML is plain-text and easy to splice.
