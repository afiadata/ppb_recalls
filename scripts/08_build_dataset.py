"""Build the Part B dataset (PPB Kenya Recalls) from Part A's data.

Writes these files into the Part B folder (default: ../ppb-kenya-recalls):

    recalls_combined.csv          every recall, 2016 onwards
    recalls_all.csv               the same, plus the filename of its PDF notice
    manifest_recalls.csv          one row per recall PDF, with the recall it belongs to
    recalls_full_text.jsonl       text of each recall PDF
    rapid_alerts.csv              every rapid alert, plus the filename of its PDF
    manifest_rapid_alerts.csv     one row per rapid alert PDF
    rapid_alerts_full_text.jsonl  text of each rapid alert PDF
    ppb_recalls_chart.png         recalls per year

It leaves the hand-written files alone: README.md, data_dictionary.md, curation_log.csv
and LICENSE.

Text that was already extracted in an earlier release is reused, so a rebuild only reads
PDFs that are new. Text comes from pdfplumber; pages with no text layer are rendered at
300 DPI with pdftoppm and read with Tesseract OCR.

Needs:  uv sync --extra dataset   and the poppler + tesseract command-line tools.
"""
import argparse
import difflib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from _paths import PDFS, PROCESSED, RAW, ROOT

MIN_TEXT_CHARS = 50  # less than this from the text layer means a scanned PDF


# ---------- text extraction ----------

def ocr(pdf_path):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "300", "-png", str(pdf_path), f"{tmp}/page"],
                       check=True, capture_output=True)
        pages = sorted(Path(tmp).glob("page*.png"))
        texts = [subprocess.run(["tesseract", str(p), "stdout"], capture_output=True, text=True).stdout
                 for p in pages]
    return "\n".join(texts).strip()


def extract(pdf_path):
    """Return (status, text): ok = text layer, ocr_ok = OCR, ocr_empty = nothing found."""
    import pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join((page.extract_text() or "") for page in pdf.pages).strip()
    if len(re.sub(r"\s", "", text)) >= MIN_TEXT_CHARS:
        return "ok", text
    text = ocr(pdf_path)
    return ("ocr_ok" if text else "ocr_empty"), text


def full_text(manifest, pdf_dir, previous_jsonl, meta_cols):
    """One JSON record per PDF; reuse earlier text where the file was already done."""
    previous = {}
    if previous_jsonl.exists():
        for line in previous_jsonl.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            previous[rec["filename"]] = rec
    records, reused = [], 0
    for row in manifest.to_dict("records"):
        fn = row["filename"]
        if fn in previous:
            status, text = previous[fn]["status"], previous[fn]["text"]
            reused += 1
        else:
            print(f"  extracting {fn}")
            status, text = extract(pdf_dir / fn)
        rec = {"filename": fn, "status": status, "text": text}
        rec.update({c: (None if pd.isna(row[c]) else row[c]) for c in meta_cols})
        records.append(rec)
    print(f"  {len(records)} records ({reused} reused, {len(records) - reused} newly extracted)")
    return records


def write_jsonl(records, path):
    with open(path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, default=_json_default) + "\n")


def _json_default(o):
    if hasattr(o, "item"):
        return o.item()  # numpy scalar
    raise TypeError(type(o))


# ---------- recalls ----------

def seq_from_filename(fn):
    m = re.match(r"^\d{4}_(\d+)\.", fn)
    return int(m.group(1)) if m else None


def build_recalls(out):
    recalls = pd.read_csv(PROCESSED / "recalls_combined.csv")
    links = pd.read_csv(RAW / "recall_pdf_links.csv").dropna(subset=["pdf_filename"])

    manifest = pd.DataFrame({
        "filename": links["pdf_filename"],
        "year": links["year"],
        "seq": links["pdf_filename"].map(seq_from_filename).astype("Int64"),
        "recall_ref": links["recall_ref"],
        "matched_product": links["product"],
        "match_method": "product_page",
    }).sort_values(["year", "filename"], key=lambda s: s.str.lower() if s.dtype == object else s)

    pdf_for_ref = manifest.groupby("recall_ref")["filename"].agg(";".join)
    recalls_all = recalls.copy()
    recalls_all["pdf_filename"] = recalls_all["recall_ref"].map(pdf_for_ref)

    recalls.to_csv(out / "recalls_combined.csv", index=False, lineterminator="\n")
    recalls_all.to_csv(out / "recalls_all.csv", index=False, lineterminator="\n")
    manifest.to_csv(out / "manifest_recalls.csv", index=False, lineterminator="\n")
    print(f"recalls: {len(recalls)} rows, {recalls_all['pdf_filename'].notna().sum()} with a PDF")

    records = full_text(manifest, PDFS / "recalls", out / "recalls_full_text.jsonl",
                        ["year", "seq", "recall_ref", "matched_product", "match_method"])
    write_jsonl(records, out / "recalls_full_text.jsonl")
    return recalls


# ---------- rapid alerts ----------

def safe_name(title):
    """The filename script 06 gives an alert's PDF."""
    return "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() + ".pdf"


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def build_alerts(out):
    alerts = pd.read_csv(RAW / "rapid_alerts.csv")
    on_disk = {p.name for p in (PDFS / "rapid_alerts").glob("*.pdf")}
    names = alerts["title"].map(safe_name)
    alerts.insert(alerts.columns.get_loc("pdf_url") + 1, "pdf_filename",
                  names.where(alerts["pdf_url"].notna() & names.isin(on_disk)))

    has_pdf = alerts.dropna(subset=["pdf_filename"])
    manifest = pd.DataFrame({
        "filename": has_pdf["pdf_filename"],
        "year": has_pdf["year"],
        "matched_title": has_pdf["title"],
        "match_score": [round(difflib.SequenceMatcher(None, _norm(f[:-4]), _norm(t)).ratio(), 2)
                        for f, t in zip(has_pdf["pdf_filename"], has_pdf["title"])],
    }).sort_values("filename", key=lambda s: s.str.lower())

    alerts.to_csv(out / "rapid_alerts.csv", index=False, lineterminator="\n")
    manifest.to_csv(out / "manifest_rapid_alerts.csv", index=False, lineterminator="\n")
    print(f"rapid alerts: {len(alerts)} rows, {len(manifest)} with a PDF")

    records = full_text(manifest, PDFS / "rapid_alerts", out / "rapid_alerts_full_text.jsonl",
                        ["year", "matched_title", "match_score"])
    write_jsonl(records, out / "rapid_alerts_full_text.jsonl")


# ---------- chart ----------

def build_chart(recalls, out, partial_year=None, partial_note=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    counts = recalls["year"].value_counts().sort_index()
    navy, red, grey, ink = "#1b5276", "#e74c3c", "#7f8c8d", "#1c1c1c"
    fig, ax = plt.subplots(figsize=(11, 6.5), dpi=180, facecolor="#fafafa")
    ax.set_facecolor("#fafafa")
    colors = [red if y == partial_year else navy for y in counts.index]
    bars = ax.bar(counts.index.astype(str), counts.values, width=0.6, color=colors, zorder=3)
    if partial_year in counts.index:
        bars[list(counts.index).index(partial_year)].set_hatch("///")
        bars[list(counts.index).index(partial_year)].set_edgecolor("#fafafa")
    for b, v in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, str(v), ha="center", va="bottom",
                fontsize=12, fontweight="bold", color=ink)
    top = int((counts.max() // 10 + 2) * 10)
    ax.set_ylim(0, top)
    ax.set_yticks(range(0, top + 1, 10))
    ax.grid(axis="y", color="#d5d8dc", zorder=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="x", labelsize=13, length=0)
    ax.tick_params(axis="y", labelsize=11, colors=grey, length=0)
    ax.set_ylabel("Number of recalls", fontsize=13, color=grey)
    n_years = counts.index.max() - counts.index.min() + 1
    fig.text(0.125, 0.94, f"{len(recalls)} medicine recalls.  {n_years} years.  Kenya.",
             fontsize=21, fontweight="bold", color=ink)
    fig.text(0.125, 0.895, "PPB Kenya Recalls Dataset  ·  AfiadataKe/ppb-kenya-recalls-dataset",
             fontsize=12, color=grey)
    if partial_year:
        ax.legend(handles=[Patch(facecolor=red, hatch="///", edgecolor="#fafafa",
                                 label=f"{partial_year} {partial_note}".strip())],
                  loc="upper left", frameon=False, fontsize=11)
    fig.subplots_adjust(top=0.85)
    fig.savefig(out / "ppb_recalls_chart.png", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("chart: ppb_recalls_chart.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the Part B dataset files from Part A.")
    parser.add_argument("--out", type=Path, default=ROOT.parent / "ppb-kenya-recalls",
                        help="Part B folder (default: ../ppb-kenya-recalls)")
    parser.add_argument("--partial-year", type=int, default=None,
                        help="highlight a year that is still in progress on the chart")
    parser.add_argument("--partial-note", default="(partial year)")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    recalls = build_recalls(args.out)
    build_alerts(args.out)
    build_chart(recalls, args.out, args.partial_year, args.partial_note)
