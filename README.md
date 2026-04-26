# Data Contracts + Great Expectations

> **Catch schema drift before it ships a bad dashboard.** Pandera-style data contracts, a Great-Expectations-compatible expectation runner, an SLA breach detector, and a PSI / chi-square drift quantifier across five source tables — wired into a FastAPI gate and a Next.js compliance cockpit.

![Python](https://img.shields.io/badge/python-3.11-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688) ![Next.js](https://img.shields.io/badge/Next.js-14-black) ![License](https://img.shields.io/badge/license-MIT-green) ![Made in Dubai](https://img.shields.io/badge/made%20in-Dubai-cf2e2e)

## Why this project
- A typical data-quality dashboard tells you *which job failed*. This one tells you *which contract was violated*, *which producer to call*, and *whether the SLA is at risk* — before the downstream model retrains on bad rows.
- Built for the messy reality where five upstream teams own five tables that all silently drift in different directions: schema changes, dropped columns, type widening, range explosions, regex breaks, freshness misses.

## Table of contents
- [Business Requirements](./docs/01_business_requirements.md)
- [Feasibility Study](./docs/02_feasibility_study.md)
- [Methodology — Contracts + GE + PSI](./docs/03_methodology.md)
- [Evaluation Plan](./docs/04_evaluation.md)
- [Data card](./data/data_card.md) - [Data sources](./data/data_sources.md)
- [Notebooks](./notebooks/) - [Source](./src/data_contracts/) - [API](./api/main.py) - [UI](./ui/app/page.tsx)
- [CLAUDE.md](./CLAUDE.md) - paste prompt to resume in this folder

## Headline results (target)

| Metric | Baseline (manual review) | Our gate | Target |
|---|---|---|---|
| Drift detection lag (hours) | 24+ | **< 1** | 23h faster |
| False-pass rate (bad rows shipped) | 12% | **< 1%** | -11 pts |
| SLA breach MTTR (hours) | 8 | **2** | -6h |
| Producer-team coverage (5 sources) | 1 / 5 | **5 / 5** | full coverage |

## Quickstart

```bash
pip install -e ".[dev]"
python -m data_contracts.data           # generate 100k+ rows across 5 tables w/ injected drift
jupyter lab notebooks/
uvicorn api.main:app --reload
cd ui && npm install && npm run dev
```

## Stack
Python - pandas - pandera-style schemas - Great Expectations (compatible) - scipy (chi-square) - PSI - FastAPI - Next.js - Tailwind

## Author
Asad - MADS @ University of Michigan - Dubai HR
