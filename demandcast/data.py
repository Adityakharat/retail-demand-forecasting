"""Public-data ingestion and auditable cleaning. Never includes customer identifiers in exports."""
import hashlib
import json
from pathlib import Path
import sqlite3
import urllib.request
import zipfile
import numpy as np
import pandas as pd

SOURCE_URL = "https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip"
EXPECTED_SHA256 = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"

def download(directory):
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    path = directory / "online_retail_II.xlsx"
    if not path.exists():
        archive = directory / "download.zip.part"
        request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "demandcast-portfolio/1.0"})
        with urllib.request.urlopen(request, timeout=90) as response, archive.open("wb") as output:
            while block := response.read(1024 * 1024): output.write(block)
        with zipfile.ZipFile(archive) as z:
            member = next(n for n in z.namelist() if Path(n).name == "online_retail_II.xlsx")
            # Read a single expected member; do not extract archive paths.
            path.write_bytes(z.read(member))
        archive.unlink()
    if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED_SHA256:
        raise ValueError("Source checksum changed. Review the upstream dataset before using it.")
    return path

def load_transactions(path):
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    return pd.concat(pd.read_excel(path, sheet_name=None).values(), ignore_index=True)

def aggregate_weekly(raw):
    aliases = {"Invoice": "invoice", "InvoiceNo": "invoice", "StockCode": "stock_code",
               "Quantity": "quantity", "InvoiceDate": "date", "Price": "unit_price",
               "UnitPrice": "unit_price", "Country": "country"}
    frame = raw.rename(columns=aliases).copy()
    needed = ["invoice", "stock_code", "quantity", "date", "unit_price", "country"]
    missing = set(needed) - set(frame)
    if missing: raise ValueError(f"Missing input columns: {sorted(missing)}")
    audit = {"raw_rows": len(frame), "steps": []}
    # Deduplicate complete source rows, including CustomerID when provided; do not
    # merge legitimate sales from different customers that share line attributes.
    def retain(mask, reason):
        nonlocal frame
        before = len(frame); frame = frame.loc[mask].copy()
        audit["steps"].append({"rule": reason, "removed": before - len(frame), "remaining": len(frame)})
    retain(~frame.duplicated(), "exact_duplicate_source_rows")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    for column in ["quantity", "unit_price"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    retain(frame[needed].notna().all(axis=1), "missing_required_value")
    retain(frame.country.eq("United Kingdom"), "non_uk_sales")
    retain(~frame.invoice.astype(str).str.upper().str.startswith("C"), "cancelled_invoice")
    retain((frame.quantity > 0) & (frame.unit_price > 0) & np.isfinite(frame.quantity) & np.isfinite(frame.unit_price), "nonpositive_or_nonfinite_quantity_or_price")
    # Exclude charges, postage, adjustments and manual non-product stock codes.
    retain(frame.stock_code.astype(str).str.fullmatch(r"\d{5}[A-Za-z]{0,2}", na=False), "non_product_stock_code")
    frame["stock_code"] = frame.stock_code.astype(str)
    frame["week"] = frame.date.dt.to_period("W-SUN").dt.start_time
    weeks = sorted(frame.week.unique())
    # Source begins/ends mid-week: drop both edge weeks conservatively.
    retain(frame.week.between(weeks[1], weeks[-2]), "incomplete_edge_weeks")
    frame = frame[["stock_code", "week", "quantity", "unit_price"]]
    with sqlite3.connect(":memory:") as connection:
        frame.to_sql("cleaned_transactions", connection, index=False)
        result = pd.read_sql_query(Path(__file__).with_name("weekly.sql").read_text(), connection)
    result["week"] = pd.to_datetime(result.week)
    audit.update(clean_rows=len(frame), weekly_rows=len(result), products=int(result.stock_code.nunique()),
                 start=str(result.week.min().date()), end=str(result.week.max().date()))
    return result, audit

def select_panel(weekly, selection_end, top_n=25):
    """Choose SKUs using only pre-validation history, then fill absent sales with zero."""
    history = weekly.loc[weekly.week < pd.Timestamp(selection_end)]
    if history.empty: raise ValueError("No history before SKU selection cutoff")
    summary = history.groupby("stock_code").agg(units=("units", "sum"), active_weeks=("week", "nunique"))
    candidates = summary.loc[summary.active_weeks >= 52].sort_values(["units", "stock_code"], ascending=[False, True])
    codes = candidates.head(top_n).index.tolist()
    if not codes: raise ValueError("Need products with at least 52 active training weeks")
    dates = pd.date_range(weekly.week.min(), weekly.week.max(), freq="W-MON")
    index = pd.MultiIndex.from_product([codes, dates], names=["stock_code", "week"])
    panel = weekly.set_index(["stock_code", "week"]).reindex(index).fillna(0).reset_index()
    return panel.sort_values(["stock_code", "week"]).reset_index(drop=True), codes
