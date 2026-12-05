# PPB Kenya Recalls: Collection & Exploration

**PV Afiadata · Part A**

This repository shows how data on medicine and medical device recalls from the
[Pharmacy and Poisons Board (PPB) of Kenya](https://web.pharmacyboardkenya.org/) was
**scraped, cleaned, categorised and explored**. It is a teaching project in
pharmacovigilance (PV) data work, using real Kenyan regulatory data.

| Part | Repository | What it holds |
|------|------------|---------------|
| **A (this repo)** | `afiadata/ppb_recalls` | Scrapers, cleaning steps, EDA notebooks, dashboard |
| **B** | [`afiadata/ppb-kenya-recalls`](https://github.com/afiadata/ppb-kenya-recalls) · [Hugging Face](https://huggingface.co/datasets/afiadata/ppb-kenya-recalls) | The curated, published dataset: recalls 2016–2025, rapid alerts, source PDFs, full-text corpus, data dictionary |

Part A is the workshop where the data gets built. Part B is the finished product.
`data/processed/recalls_combined.csv` here is the same file published in Part B.

---

## Quick start

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/) (or plain `pip`, see below).

```bash
git clone https://github.com/afiadata/ppb_recalls.git
cd ppb_recalls
uv sync                      # installs dependencies into .venv
uv run jupyter lab           # open the notebooks/ folder
```

<details>
<summary>Without uv</summary>

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install requests beautifulsoup4 pandas matplotlib seaborn scipy jupyterlab ipykernel
```
</details>

The data is already included, so you can start with the notebooks without scraping anything.

---

## Project layout

```
ppb_recalls/
├── scripts/            # the pipeline, numbered in the order you would run it
├── notebooks/          # exploratory analysis, numbered in reading order
├── data/
│   ├── raw/            # straight from the scrapers, untouched
│   ├── processed/      # cleaned, merged and categorised tables
│   ├── reference/      # hand-built lookup tables (keyword → recall category)
│   └── pdfs/           # downloaded PDFs (not in git, see below)
├── figures/            # charts exported from the notebooks
└── dashboard/          # Streamlit dashboard over recalls_combined.csv
```

---

## The pipeline

```
 PPB website
     │
     ├─ 01_scrape_recalls_2016_2021.py   → data/raw/recalls_2016_2021.csv
     ├─ 02_scrape_recalls_2022_2025.py   → data/raw/recalls_2022_2025.csv
     ├─ 03_scrape_rapid_alerts.py        → data/raw/rapid_alerts.csv
     ├─ 04_scrape_recall_product_links.py→ data/raw/product_info.csv
     │       └─ 05_download_recall_pdfs.py      → data/pdfs/recalls/
     └─ 06_download_rapid_alert_pdfs.py  → data/pdfs/rapid_alerts/
                                                    │
 manual review & correction ────────────────────────┘
     │   data/raw/recalls_2022_2025.csv + recalls_2025_update.csv
     │   → data/processed/recalls_2022_2025_corrected.csv
     │
     ├─ notebooks/01_merge_recalls.ipynb → data/processed/recalls_combined.csv  ──► Part B
     └─ 07_categorize_reasons.py         → data/processed/reasons_with_year.csv
                                           data/processed/category_summary_2022_2025.csv
```

Run any script from the project root:

```bash
uv run python scripts/07_categorize_reasons.py
```

> **Note on scraping.** Scripts 01–06 hit the live PPB website. Its page structure and URLs
> change over time (for example, the 2024 recalls page has its own URL), so a scraper that
> worked last year may need fixing. Treat that as part of the exercise. Please be polite:
> the scripts pause between requests, so don't remove those pauses.

### PDFs

The source PDFs (about 50 MB) are **not stored in this repo**. Either:

- run `scripts/05_download_recall_pdfs.py` and `scripts/06_download_rapid_alert_pdfs.py`, or
- download them from **Part B**, which also provides the extracted full text as JSONL.

---

## Notebooks

| # | Notebook | What you'll learn |
|---|----------|-------------------|
| 01 | `01_merge_recalls.ipynb` | Stacking two differently-shaped sources into one table; recalls over time |
| 02 | `02_recall_reasons.ipynb` | Turning free-text recall reasons into categories; trends 2022–2025 |
| 03 | `03_manufacturers.ipynb` | Which manufacturers recall most, and why |
| 04 | `04_manufacturer_chi_square.ipynb` | Contingency tables and a chi-square test of manufacturer vs. recall reason |

## Dashboard

```bash
uv sync --extra dashboard
uv run streamlit run dashboard/app.py
```

---

## Data at a glance

| File | Rows | Notes |
|------|-----:|-------|
| `raw/recalls_2016_2021.csv` | 78 | No official `recall_ref` before 2022 |
| `raw/recalls_2022_2025.csv` | 74 | Scraped through April 2025 |
| `raw/recalls_2025_update.csv` | 44 | Full 2025 re-scrape |
| `raw/rapid_alerts.csv` | 61 | 2018–2025, PPB and WHO alerts |
| `raw/product_info.csv` | 78 | Links to individual recall pages / PDFs |
| `processed/recalls_combined.csv` | 183 | **Final recalls table, 2016–2025** (= Part B) |

Column definitions are in Part B's
[`data_dictionary.md`](https://github.com/afiadata/ppb-kenya-recalls/blob/main/data_dictionary.md).

---

## Ideas for students

- Re-run the 2022–2025 scraper and diff the result against `data/raw/`. What changed on the PPB site?
- Run `07_categorize_reasons.py` on `recalls_2022_2025_corrected.csv` instead, which covers all of 2025. Do the category trends hold?
- Find the recalls that end up in the `Other` category (`processed/other_reasons.csv`) and extend the keyword rules.
- Local vs. international manufacturers: is there a difference in recall reasons?
- Use the full-text corpus in Part B to extract fields the website tables don't have, such as recall class and dosage form.

---

## License

- **Code**: [MIT](LICENSE)
- **Data** (`data/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), the same license as Part B.
  *Attribution: PPB Kenya Recalls Dataset, compiled by Afiadata. Original source: Pharmacy and Poisons Board of Kenya.*

This data is not a substitute for official PPB communications. Always check the PPB website for current safety information.
