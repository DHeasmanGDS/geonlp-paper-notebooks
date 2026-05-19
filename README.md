# GeoNLP Paper Notebooks

Reproducible Jupyter notebooks that generate the corpus statistics, tables, and figures for:

> Heasman, D. and Eglington, B. (in preparation). *A Reproducible Pipeline for Constructing Domain-Specific Text Corpora from Scholarly Literature: A Case Study in Geoscience Using the xDD Snippet API.*

This repo is **separate from the MSc notebooks** ([msc-geonlp-notebooks](https://github.com/DHeasmanGDS/msc-geonlp-notebooks)) so the MSc submission record stays untouched. These notebooks target the **current**, post-rebuild corpus (snapshot 2026-05-18, ~18.66M xDD documents) and the live production database that powers [app.terra-datasystems.com](https://app.terra-datasystems.com).

## What this repo is for

The data extraction, preprocessing, and statistics computation are all done by a privately-hosted production application (`geo-nlp-portal`, source available on request from the corresponding author). The MSc notebooks duplicated that logic for prototyping; these paper notebooks **don't re-implement extraction**, they **query the live database** and produce paper-ready outputs:

| Notebook | Purpose | Paper section |
|---|---|---|
| `01_corpus_stats.ipynb` | Headline corpus numbers + Table 3 representative subset | §4.1, Table 3 |
| `02_case_study_volcanic_arc.ipynb` | Top-20 PMI partners for `volcanic arc` | §4.2, Table 4 |
| `03_figures.ipynb` | Figure 3 (Zipf), Figure 4 (network), Figure 5 (wordcloud) | §4.1–4.2 |
| `04_seed_terms.ipynb` | Full seed-term list + per-term snippet counts | Supplementary Material |

Re-running the notebooks regenerates every table and figure deterministically. Outputs go to `tables/` (CSV + LaTeX) and `figures/` (PNG + SVG).

## Repository layout

```
geonlp-paper-notebooks/
├── notebooks/
│   ├── 01_corpus_stats.ipynb
│   ├── 02_case_study_volcanic_arc.ipynb
│   ├── 03_figures.ipynb
│   └── 04_seed_terms.ipynb
├── src/
│   ├── db.py        # SQLAlchemy engine from .env
│   ├── stats.py     # Aggregate-stats queries
│   └── figures.py   # matplotlib + wordcloud + networkx helpers
├── figures/         # generated PNG/SVG
├── tables/          # generated CSV/LaTeX
├── .env.example     # template for DB credentials
├── environment.yml  # conda environment spec
├── LICENSE
└── README.md
```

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

The notebooks expect read access to the production `geonlp_db` schema (or a clone of it). Connection details are read from `.env` in the repo root.

## Reproducibility

All notebooks pin to a single snapshot date via `services.mining_config.SNAPSHOT_MAX_ACQUIRED` (currently `2026-05-18`). The database also stores `mining_max_acquired` per row, so even if the snapshot is later refreshed, the paper's exact numbers can be recovered by filtering on that date.

## Licensing

Code and notebooks are released under the [MIT License](LICENSE).

Data outputs derived from xDD (snippet counts, co-occurrence statistics, BibJSON metadata) are governed by xDD's [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) licence. When citing derived data, attribute both:

- Heasman, D. and Eglington, B. (in preparation). *A Reproducible Pipeline for Constructing Domain-Specific Text Corpora from Scholarly Literature: A Case Study in Geoscience Using the xDD Snippet API.*
- Peters, S.E., Ross, I.A., and Rekatsinas, M.L. (2023). xDD: a platform for text and data mining from scholarly publications.

## Related repositories

- **[msc-geonlp-notebooks](https://github.com/DHeasmanGDS/msc-geonlp-notebooks)** — Original MSc notebooks (kept frozen for thesis-record purposes).
- **geo-nlp-portal** — Production FastAPI + PostgreSQL application that runs the actual mining pipeline. Privately hosted; source available on request from the corresponding author. The deployed application is publicly accessible at [app.terra-datasystems.com](https://app.terra-datasystems.com).
