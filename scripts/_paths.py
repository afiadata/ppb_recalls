"""Shared project paths, so scripts work no matter which folder you run them from."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"              # direct output of the scrapers
PROCESSED = DATA / "processed"  # cleaned / derived tables
REFERENCE = DATA / "reference"  # hand-made lookup tables
PDFS = DATA / "pdfs"            # downloaded PDFs (gitignored)

for _d in (RAW, PROCESSED, PDFS):
    _d.mkdir(parents=True, exist_ok=True)
