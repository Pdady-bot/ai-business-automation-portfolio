import hashlib
import io
import math
import re
import sqlite3
import time
from urllib.error import HTTPError

import streamlit as st
from pypdf import PdfReader

from ai import ask, invoice_ai, setup
from invoices import approve, export, extract, review_batch
from storage import DATA, connect


def classify(name, raw):
    """Read labeled invoices locally. Keep mismatches for reconciliation."""
    if len(raw) > 8_000_000 or not raw:
        return "Review", "Use a nonempty file up to 8 MB."
    if name.lower().endswith((".jpeg", ".jpg", ".png")):
        return "Vision", None
    try:
        if name.lower().endswith(".pdf"):
            pdf = PdfReader(io.BytesIO(raw))
            if not 1 <= len(pdf.pages) <= 12:
                return "Review", "Use one invoice with up to 12 pages."
            pages = [page.extract_text() or "" for page in pdf.pages]
            if any(len(page.strip()) < 20 for page in pages):
                if len(pages) > 4:
                    return "Review", "Vision accepts up to four pages."
                return "Vision", None
            text = "\n".join(pages)
        else:
            text = raw.decode("utf-8-sig")
        fields = extract("invoice.txt", text.encode())
    except Exception:
        return "Review", "Unable to read this document. Check its format and password protection."
    amount = re.fullmatch(r"\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?", fields["total"])
    if all(fields.values()) and amount:
        return "Local", fields
    if not text.strip() or len(text) > 12000:
        return "Review", "Provide a shorter invoice with readable text."
    return "AI text", text


def read_text(text):
    result = ask(
        "Extract a single invoice. Return vendor, ref (invoice number), po (purchase order), "
        "total (grand total in decimal digits without grouping) and currency (ISO code). "
        "Use strings. Leave uncertain values empty. Never convert currency.", text)
    if result.get("currency") != "USD":
        raise ValueError("USD currency required")
    return {k: str(result.get(k) or "").strip() for k in ("vendor", "ref", "po", "total")}


def process(batch, cache):
    """Save each success immediately so a retry skips completed requests."""
    for name, raw, key, method, value in batch:
        if key in cache or method == "Review":
            continue
        try:
            with st.spinner(f"Processing {name}"):
                cache[key] = invoice_ai(name, raw) if method == "Vision" else read_text(value)
        except HTTPError as exc:
            if exc.code == 429:
                delay = (exc.headers or {}).get("Retry-After", "")
                hint = "Check your Groq limits before resuming."
                if delay.isdigit():
                    st.session_state["invoice_retry_at"] = time.time() + int(delay)
                    hint = f"Resume in {delay} seconds."
                st.warning("Groq rate limit reached. Completed results are saved in this session. " + hint)
            else:
                st.error(f"Groq returned HTTP {exc.code}. Completed results are saved.")
            return
        except Exception as error:
            st.error(f"Could not process {name} ({type(error).__name__}). Check USD currency and readability.")
            return


st.set_page_config(page_title="Invoice review", layout="wide")
ready = setup()
st.title("Meridian Supply · Invoice review")
st.caption("USD purchase-order reconciliation")
mode = st.radio("Invoice source", ["Sample batch", "Upload files"], horizontal=True)
if mode == "Sample batch":
    files = [(f.name, f.read_bytes()) for f in sorted((DATA / "invoices").glob("*.pdf"))]
else:
    uploaded = st.file_uploader("PDF, TXT, PNG or JPEG · one invoice per file",
                                type=["pdf", "txt", "png", "jpg", "jpeg"], accept_multiple_files=True)
    files = [(f.name, f.getvalue()) for f in uploaded]

cache = st.session_state.setdefault("hybrid_results", {})
batch = []
for name, raw in files:
    key = (name.lower().split(".")[-1], hashlib.sha256(raw).digest())
    method, value = classify(name, raw)
    if method == "Local":
        cache[key] = value
    batch.append((name, raw, key, method, value))

pending = {key for _, _, key, method, _ in batch if key not in cache and method != "Review"}
if files:
    st.caption(" · ".join(f"{label}: {sum(item[3] == label for item in batch)}"
                           for label in ("Local", "AI text", "Vision", "Review")))
if pending:
    st.info("Groq receives text for unfamiliar layouts and images for scans or photos. Keep this tab open to resume.")
    wait = math.ceil(st.session_state.get("invoice_retry_at", 0) - time.time())
    if wait > 0:
        st.warning(f"Wait {wait} seconds, then click below to resume.")
    if st.button(f"Process remaining files with Groq ({len(pending)})", disabled=not ready):
        if wait <= 0:
            process(batch, cache)
    if not ready:
        st.warning("Groq credentials are required for the remaining files.")
elif files and all(item[3] == "Local" for item in batch):
    st.success("All files read locally. Zero Groq requests.")

# Preserve each uploaded copy for duplicate checks, even when extraction was shared.
resolved = []
for name, _, key, method, value in batch:
    if key in cache:
        resolved.append((name, dict(cache[key], method=method)))
    else:
        st.write(name, value if method == "Review" else "Awaiting extraction")
complete = len(resolved) == len(batch)
with connect() as db:
    rows = review_batch(db, resolved, lambda name, row: row)
    a, b, c = st.columns(3)
    a.metric("Files processed", f"{len(rows)} / {len(batch)}")
    b.metric("Ready for approval", sum(not r["issues"] for r in rows) if complete else 0)
    c.metric("Needs review", sum(bool(r["issues"]) for r in rows) + len(batch) - len(rows))
    if not complete:
        st.caption("Finish extraction or remove unreadable files before approval so duplicates can be checked across the batch.")
    for i, row in enumerate(rows):
        status = ", ".join(row["issues"]) or ("Matched" if complete else "Pending full batch")
        with st.expander(f"{row['file']} · {row['method']} · {status}", expanded=not row["issues"]):
            st.write({k: row[k] for k in ["vendor", "ref", "po", "total"]})
            if row["issues"]:
                st.write("Check the original document and resolve the discrepancy before approval.")
            elif st.button("Approve invoice", key=f"approve_{i}", disabled=not complete):
                try:
                    approve(db, row)
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.warning("Invoice already recorded.")
    st.subheader("Approved ledger")
    st.dataframe([dict(r) for r in db.execute("SELECT vendor,ref,po,total,decision FROM invoices ORDER BY id DESC")])
    st.download_button("Download approved invoices · Excel", export(db), "approved-invoices.xlsx")
        
