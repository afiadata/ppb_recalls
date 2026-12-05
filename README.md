# PPB Kenya Recalls: Collection & Exploration

**PV Afiadata · Part A**

This repository shows how data on medicine and medical device recalls from the
[Pharmacy and Poisons Board (PPB) of Kenya](https://web.pharmacyboardkenya.org/) was
**scraped, cleaned, categorised and explored**. It is a teaching project in
pharmacovigilance (PV) data work, using real Kenyan regulatory data.

| Part | Repository | What it holds |
|------|------------|---------------|
| **A (this repo)** | `afiadata/ppb_recalls` | Scrapers, cleaning steps, EDA notebooks, dashboard |
| **B** | [`afiadata/ppb-kenya-recalls`](https://github.com/afiadata/ppb-kenya-recalls) · [Hugging Face](https://huggingface.co/datasets/AfiadataKe/ppb-kenya-recalls-dataset) | The curated, published dataset: recalls 2016–2026, rapid alerts, source PDFs, full-text corpus, data dictionary |

Part A is the workshop where the data gets built. Part B is the finished product, and
script 08 builds it from this repo.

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
     ├─ 01_scrape_recalls_2016_2021.py    → data/raw/recalls_2016_2021.csv
     ├─ 02_scrape_recalls_2022_onwards.py → data/raw/recalls_2022_onwards.csv
     ├─ 03_scrape_rapid_alerts.py         → data/raw/rapid_alerts.csv
     ├─ 04_scrape_recall_product_links.py → data/raw/product_info.csv
     │       └─ 05_download_recall_pdfs.py       → data/pdfs/recalls/
     │                                             data/raw/recall_pdf_links.csv
     └─ 06_download_rapid_alert_pdfs.py   → data/pdfs/rapid_alerts/
     │
     ├─ notebooks/01_merge_recalls.ipynb  → data/processed/recalls_combined.csv
     ├─ 07_categorize_reasons.py          → data/processed/reasons_with_year.csv
     │                                      data/processed/category_summary.csv
     └─ 08_build_dataset.py               → ../ppb-kenya-recalls/  (Part B)
```

Run any script from the project root. The scrapers take `--start`, `--end` and `--out`:

```bash
uv run python scripts/07_categorize_reasons.py
uv run python scripts/02_scrape_recalls_2022_onwards.py --start 2026 --end 2026 --out new_2026.csv
```

### Adding a new year

PPB opens a new page each year, and every scraper keeps a table of those URLs (the 2024
page, for example, is `Product%20recalled%202024`). To add a year: find the new page on the
PPB site, add it to the `years` table in scripts 02 and 04 (script 03 builds the alerts URL
itself), raise `--end`, re-run 02–07, re-run the notebooks, then run 08 to rebuild Part B.

### Building Part B

```bash
uv sync --extra dataset          # pdfplumber; also needs poppler and tesseract installed
uv run python scripts/08_build_dataset.py --partial-year 2026 --partial-note "(to end of July)"
```

Script 08 writes the data files, manifests, full text and chart into `../ppb-kenya-recalls`.
It reuses text already extracted in the previous release, so only new PDFs are read. It
does not touch Part B's README, data dictionary or curation log, which are written by hand.

Each recall PDF is linked to its recall through the PDF link on the recall's own PPB page
(`data/raw/recall_pdf_links.csv`, from script 05). The number at the start of PPB's PDF
filenames is not reliable for this: in 2025 it was off by one or more for six recalls.

> **Note on scraping.** Scripts 01–06 hit the live PPB website. Its page structure and URLs
> change over time (for example, the 2024 recalls page has its own URL), so a scraper that
> worked last year may need fixing. Treat that as part of the exercise. Please be polite:
> the scripts pause between requests, so don't remove those pauses.

### PDFs

The source PDFs (about 50 MB) are **not stored in this repo**. Either:

- run `scripts/05_download_recall_pdfs.py` and `scripts/06_download_rapid_alert_pdfs.py`, or
- download them from **Part B** on [Hugging Face](https://huggingface.co/datasets/AfiadataKe/ppb-kenya-recalls-dataset/tree/main), which also provides the extracted full text as JSONL.

---

## Student workbook

`docs/index.html` is a guided, personalised workbook for students, served with GitHub Pages
(Settings → Pages → branch `main`, folder `/docs`). Students sign up with their name and
email, answer five baseline questions, then work through the four learning outcomes as
17 checked tasks. At the end they answer the same five questions again, so each student's
learning gain is measured.

Two submissions per student go to AfiaData through Formspree: one at sign-up and one on
finishing. Set the form ID in the `PV_CONFIG` block at the top of the page. Progress is
saved in the student's own browser between visits.

## Notebooks

| # | Notebook | What you'll learn |
|---|----------|-------------------|
| 01 | `01_merge_recalls.ipynb` | Stacking two differently-shaped sources into one table; recalls over time |
| 02 | `02_recall_reasons.ipynb` | Turning free-text recall reasons into categories; trends from 2022 onwards |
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
| `raw/recalls_2022_onwards.csv` | 121 | 2022 to July 2026 |
| `raw/rapid_alerts.csv` | 67 | 2018 to August 2026, PPB and WHO alerts |
| `raw/product_info.csv` | 121 | Link to each recall's own PPB page |
| `raw/recall_pdf_links.csv` | 121 | The PDF each recall page links (116 have one) |
| `processed/recalls_combined.csv` | 199 | **Final recalls table, 2016–2026** |
| `processed/reasons_with_year.csv` | 121 | Recalls from 2022 with a reason category |

Last scraped: 5 December 2026.

Column definitions are in Part B's
[`data_dictionary.md`](https://github.com/afiadata/ppb-kenya-recalls/blob/main/data_dictionary.md).

---

## Ideas for students

- Re-run the scrapers and diff the result against `data/raw/`. What changed on the PPB site?
- 34 of the 121 recalls from 2022 onwards fall into `Other`. Newer notices say "failed to comply" rather than "failure to comply", or describe a colour without the word "change". Extend the keyword rules in script 07 and see how the trends move.
- Local vs. international manufacturers: is there a difference in recall reasons?
- Use the full-text corpus in Part B to extract fields the website tables don't have, such as recall class and dosage form.

---

## License

- **Code**: [MIT](LICENSE)
- **Data** (`data/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), the same license as Part B.
  *Attribution: PPB Kenya Recalls Dataset, compiled by Afiadata. Original source: Pharmacy and Poisons Board of Kenya.*

This data is not a substitute for official PPB communications. Always check the PPB website for current safety information.
