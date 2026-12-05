"""Download the PDF notice for each recall and record which PDF belongs to which recall.

Every recall in data/raw/product_info.csv has its own page on the PPB website, and that
page links the official PDF notice. This script visits each page, downloads the PDF to
data/pdfs/recalls/ as "<year>_<original filename>", and writes the link between recall and
PDF to data/raw/recall_pdf_links.csv.

Taking the link from the recall's own page is exact. Guessing it from the number in the
PDF filename is not: PPB's file numbering drifts away from the official recall_ref.
"""
import argparse
import os
import time
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from _paths import PDFS, RAW

PRODUCT_INFO = RAW / "product_info.csv"
LINKS = RAW / "recall_pdf_links.csv"
LINK_COLUMNS = ["year", "recall_ref", "product", "page_url", "pdf_url", "pdf_filename"]


def pdf_links_on_page(url):
    """Return the absolute URLs of every PDF linked from a page."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")
    links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=True)]
    return list(dict.fromkeys(u for u in links if u.lower().endswith(".pdf")))


def download(pdf_url, filename):
    """Download one PDF unless it is already on disk."""
    if filename.exists():
        print(f"Already have {filename.name}, skipping")
        return
    print(f"Downloading {pdf_url}")
    response = requests.get(pdf_url, stream=True, timeout=60)
    response.raise_for_status()
    with open(filename, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    time.sleep(1)  # be polite to the server


def collect(products, folder):
    """Visit each recall page, download its PDF(s), return one row per recall and PDF."""
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for _, item in products.iterrows():
        base = {"year": item["year"], "recall_ref": item["recall_ref"],
                "product": item["product"], "page_url": item["url"]}
        url = item["url"]
        if not isinstance(url, str) or not url.startswith("http"):
            print(f"No usable page link for {item['recall_ref']} ({item['product']}): {url!r}")
            rows.append({**base, "pdf_url": None, "pdf_filename": None})
            continue
        print(f"Checking {url}")
        try:
            pdf_urls = pdf_links_on_page(url)
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            pdf_urls = []
        if not pdf_urls:
            rows.append({**base, "pdf_url": None, "pdf_filename": None})
        for pdf_url in pdf_urls:
            filename = folder / f"{item['year']}_{os.path.basename(pdf_url)}"
            try:
                download(pdf_url, filename)
                rows.append({**base, "pdf_url": pdf_url, "pdf_filename": filename.name})
            except requests.exceptions.RequestException as e:
                print(f"Error downloading {pdf_url}: {e}")
                rows.append({**base, "pdf_url": pdf_url, "pdf_filename": None})
        time.sleep(1)  # be polite to the server
    return pd.DataFrame(rows, columns=LINK_COLUMNS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download recall PDFs and record which PDF belongs to which recall.")
    parser.add_argument("--year", type=int, default=None, help="only this year (default: all years)")
    args = parser.parse_args()

    products = pd.read_csv(PRODUCT_INFO)
    if args.year:
        products = products[products["year"] == args.year]

    links = collect(products, PDFS / "recalls")

    # Keep earlier years' links when only one year was refreshed
    if LINKS.exists():
        old = pd.read_csv(LINKS)
        links = pd.concat([old[~old["year"].isin(products["year"].unique())], links])
    links = links.sort_values(["year", "recall_ref"], kind="stable")
    links.to_csv(LINKS, index=False, lineterminator="\n")
    found = links["pdf_filename"].notna().sum()
    print(f"Saved {len(links)} rows ({found} with a PDF) to {LINKS}")
