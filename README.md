# GeoNLP Paper Notebooks
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20543278.svg)](https://doi.org/10.5281/zenodo.20543278)

Reproducible Jupyter notebooks that generate the corpus statistics, tables, and figures for:

> Heasman, D. and Eglington, B. (submitted to *Computers & Geosciences*). *A Reproducible Pipeline for Constructing Domain-Specific Text Corpora from Scholarly Literature: A Case Study in Geoscience Using the xDD Snippet API.*

This repo is **separate from the MSc notebooks** ([msc-geonlp-notebooks](https://github.com/DHeasmanGDS/msc-geonlp-notebooks)) so the MSc submission record stays untouched. These notebooks target the paper's corpus (snapshot pinned 2026-05-18, 18,660,524 xDD documents; submission cutoff 2026-08-15) and the production database that powers [app.terra-datasystems.com](https://app.terra-datasystems.com).

## What you can run without database access

The mined corpus itself cannot be redistributed: snippets and the tables derived from them are
governed by xDD's Creative Commons Attribution-NonCommercial 4.0 licence, so this repository ships
no database dump. Everything the paper reports is still inspectable without credentials:

- **Committed outputs.** `tables/` holds Table 3 and Table 4 as CSV and LaTeX plus the supplementary
  seed-term list; `figures/` holds Figures 3, 4 and 5 as submitted, including the
  publication-resolution renders.
- **Committed inputs.** `data/supplementary_s1_seed_terms.csv` defines the paper's term cohort, and
  `data/figure_3_term_subset.csv` the Figure 3 term list together with its published values.
- **A credential-free endpoint.** Any term's co-occurrence, PMI and NPMI values can be re-checked
  through the public API, for example
  <https://app.terra-datasystems.com/api/network/expand?term=porphyry&order=pmi&top_n=6>.
- **Database-free demonstrations.** In the pipeline repository, notebooks `02_preprocess_demo.py`,
  `03_pmi_walkthrough.py` and `04_in_stream_pruning_demo.py` run on synthetic input with no database
  at all, and `05_mine_one_term.py` mines one term against the public xDD API.

The four notebooks in *this* repository do need read access to the production PostgreSQL database,
because their purpose is to assert the manuscript's published numbers against the live source. Without
credentials, read them together with the committed outputs above: each notebook carries its executed
output, including the passing verification cells.

## Computational requirements

Commodity x86-64 hardware. **No GPU is required and none is used.** Python 3.11 with the packages in
`environment.yml`. Peak memory stays within about 1 GiB: the largest committed input is a 2.6 MB CSV,
and the heaviest single step is rendering Figure 5 at publication resolution. Each notebook completes
in minutes on a laptop, with runtime dominated by database round-trips rather than local computation;
`03_figures.ipynb` is the longest, because it renders three figures.

## What this repo is for

The data extraction, preprocessing, and statistics computation are done by the production application. Its code — services, mining workers, database schema, migrations, deployment manifests — is archived publicly at [geonlp-pipeline-paper-2026](https://github.com/DHeasmanGDS/geonlp-pipeline-paper-2026) (DOI: [10.5281/zenodo.20543278](https://doi.org/10.5281/zenodo.20543278)). The notebooks here **don't re-implement extraction**; they **query the database** and produce the paper's tables and figures:

| Notebook | Purpose | Paper location |
|---|---|---|
| `01_corpus_stats.ipynb` | Headline corpus numbers (cohort-scoped) + Table 3 representative subset | Abstract, §4.1, Table 3 |
| `02_case_study_porphyry.ipynb` | Top-20 PMI partners for `porphyry`, verified row-by-row against the published Table 4 | §4.2, Table 4 |
| `03_figures.ipynb` | Figure 3 (term-frequency distribution), Figure 4 (network, via the committed harness), Figure 5 (word cloud) | §4.1–4.2 |
| `04_seed_terms.ipynb` | Supplementary seed-term list from the committed S1 artifact + live counts | Supplementary Material |

**Generated outputs are committed** (`tables/`, `figures/`), so every published table and figure can be inspected — and diffed against a re-run — without any setup.

## The cohort, and why re-runs stay reproducible

The paper reports the corpus **as of its 2026-08-15 submission cutoff**: the 38,311 mined terms flagged in Supplementary Material S1, committed here at `data/supplementary_s1_seed_terms.csv`. Every per-term and per-pair statistic in the database records the snapshot constants it was computed under and is frozen at mining time, so mining that continued after the cutoff *extends* the corpus without altering this cohort. Notebook 01 restricts its aggregates to the S1 term list and asserts the published headline numbers exactly; notebook 02 asserts all twenty rows of the published Table 4. If the database ever disagreed with the manuscript, these notebooks would fail loudly rather than produce silently different numbers.

## Figure 4 without private code

The published Figure 4 is a render of the web application's interactive network view. It is reproducible **without the application source** from `figures/source/figure_4_harness/`: the graph data was fetched from the application's public `/api/network/expand` endpoint (queries documented in the harness README), and `render.js` replays it through the same vis-network 9.1.9 build, options and sizing formulas at publication resolution. The committed render is `figures/figure_4_cooccurrence_network_porphyry.png`. Any node's statistics can be spot-checked without credentials, e.g.:

```
https://app.terra-datasystems.com/api/network/expand?term=porphyry&order=pmi&top_n=6
```

## Figure 5 is generated here, verbatim

The submitted Figure 5 (the porphyry word cloud) **is** this repo's committed
`figures/figure_5_wordcloud_porphyry_publication.png`, byte for byte. Notebook 03 renders it with
a fixed seed (`random_state=42`) and exports it at journal resolution, so a re-run under the
pinned environment reproduces the same layout deterministically (across different wordcloud or
freetype builds the placement is still seeded, though rasterized bytes may differ). An earlier
pre-submission draft of this figure came from an unseeded interactive render whose layout could
not be reproduced; it was replaced by this seeded render at submission (2026-09-10), same data
and top-50-by-count content throughout.

## Setup

```bash
# 1. Clone
git clone https://github.com/DHeasmanGDS/geonlp-paper-notebooks.git
cd geonlp-paper-notebooks

# 2. Create environment
conda env create -f environment.yml
conda activate geonlp-paper

# 3. Configure database credentials
cp .env.example .env
# edit .env with your PostgreSQL connection details

# 4. Launch notebooks
jupyter lab
```

The notebooks expect read access to the `geonlp_db` schema (or a clone of it rebuilt with [geonlp-pipeline-paper-2026](https://github.com/DHeasmanGDS/geonlp-pipeline-paper-2026)). Without credentials you can still evaluate everything this repo claims: the committed `tables/` and `figures/` are the paper's artifacts, the committed notebooks carry their executed outputs including the passing verification cells, and the public API above serves the same statistics the notebooks query.

## Repository layout

```
geonlp-paper-notebooks/
├── notebooks/
│   ├── 01_corpus_stats.ipynb
│   ├── 02_case_study_porphyry.ipynb
│   ├── 03_figures.ipynb
│   └── 04_seed_terms.ipynb
├── src/
│   ├── db.py        # SQLAlchemy engine from .env
│   ├── stats.py     # Aggregate + cohort-scoped statistics queries
│   └── figures.py   # matplotlib / wordcloud figure builders
├── data/
│   ├── supplementary_s1_seed_terms.csv   # S1: the paper's term cohort
│   └── figure_3_term_subset.csv          # Figure 3's term subset + published values
├── figures/         # committed PNG/SVG outputs, plus sources
│   └── source/
│       ├── figure_1_pipeline.drawio
│       ├── figure_2_schema.drawio
│       └── figure_4_harness/             # public-API render harness for Figure 4
├── tables/          # committed CSV/LaTeX outputs
├── .env.example     # template for DB credentials
├── environment.yml  # conda environment spec
├── LICENSE
└── README.md
```

## Reproducibility

All queries pin to the snapshot date `2026-05-18` (set in `.env`; the database also stores `mining_max_acquired` per row). Combined with the S1 cohort scoping above, the paper's exact numbers are recoverable at any time, regardless of how much the live corpus has grown since.

## Licensing

Code and notebooks are released under the [MIT License](LICENSE).

Data outputs derived from xDD (snippet counts, co-occurrence statistics, seed-term lists) are governed by xDD's [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) licence. When citing derived data, attribute both:

- Heasman, D. and Eglington, B. (submitted to *Computers & Geosciences*). *A Reproducible Pipeline for Constructing Domain-Specific Text Corpora from Scholarly Literature: A Case Study in Geoscience Using the xDD Snippet API.*
- Peters, S.E., Ross, I.A., and Rekatsinas, M.L. (2023). xDD: a platform for text and data mining from scholarly publications.

## Related repositories

- **[geonlp-pipeline-paper-2026](https://github.com/DHeasmanGDS/geonlp-pipeline-paper-2026)** — Public archive of the production pipeline: services, workers, schema, migrations, deployment manifests (DOI: 10.5281/zenodo.20543278).
- **[msc-geonlp-notebooks](https://github.com/DHeasmanGDS/msc-geonlp-notebooks)** — Original MSc notebooks (kept frozen for thesis-record purposes).
- **[app.terra-datasystems.com](https://app.terra-datasystems.com)** — The deployed application: browser access to co-occurrence, PMI and NPMI rankings, plus the public expansion API used by the Figure 4 harness.
