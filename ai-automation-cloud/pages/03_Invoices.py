import hashlib
import io
import math
import re
import sqlite3
import subprocess
from PIL import Image, ImageOps
import time
from urllib.error import HTTPError

import streamlit as st
from pypdf import PdfReader

from ai import ask, invoice_ai, setup
from invoices import approve, export, extract, review_batch
from storage import DATA, connect


def parse_ocr(text):
    labels = {"vendor": "Vendor", "ref": "Invoice", "po": "PO", "total": "Total USD"}
    fields = {}
    for key, label in labels.items():
        pattern = r"^[ \t]*" + label + r"(?:[ \t]*[:：][ \t]*|[ \t]+)([^\r\n]+)$"
        hits = re.findall(pattern, text, re.I | re.M)
        if len(hits) != 1:
            return None
        fields[key] = hits[0].strip()
    fields["po"] = re.sub(r"^P[O0]\s*[-–]\s*", "PO-", fields["po"], flags=re.I)
    if (fields["vendor"] and re.fullmatch(r"[A-Za-z0-9-]+", fields["ref"])
            and re.fullmatch(r"PO-[0-9]+", fields["po"])
            and re.fullmatch(r"\$?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\.[0-9]{2}", fields["total"])):
        return fields


def local_ocr(raw):
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in ("JPEG", "PNG") or image.width * image.height > 12000000:
                return "Review", "Use a JPEG or PNG up to 12 megapixels."
            gray = ImageOps.autocontrast(ImageOps.exif_transpose(image).convert("L"))
            if max(gray.size) < 1200:
                gray = gray.resize((gray.width * 2, gray.height * 2), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            gray.save(buf, format="PNG")
        for mode in ("6", "11"):
            result = subprocess.run(
                ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", mode],
                input=buf.getvalue(), capture_output=True, timeout=10, check=True)
            fields = parse_ocr(result.stdout.decode("utf-8").replace("\r", ""))
            if fields:
                return "Local OCR", fields
        return "Vision", "Local OCR could not verify all four invoice fields."
    except FileNotFoundError:
        return "Vision", "Tesseract is unavailable. Check packages.txt in the repository root."
    except subprocess.TimeoutExpired:
        return "Vision", "Local OCR timed out."
    except (OSError, ValueError, subprocess.SubprocessError, Image.DecompressionBombError):
        return "Vision", "Local OCR could not read the image. Check the file and OCR installation."


def classify(name, raw):
    """Read labeled invoices locally. Keep mismatches for reconciliation."""
    if len(raw) > 8_000_000 or not raw:
        return "Review", "Use a nonempty file up to 8 MB."
    if name.lower().endswith((".jpeg", ".jpg", ".png")):
        return local_ocr(raw)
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


from studio_ui import banner, section, invoice_fields
ready = setup()
banner(2)
section(1, "Invoice source")
mode = st.radio("Invoice source", ["Sample batch", "Upload files"], horizontal=True, label_visibility="collapsed")
if mode == "Sample batch":
    files = [(f.name, f.read_bytes()) for f in sorted((DATA / "invoices").glob("*.pdf"))]
else:
    uploaded = st.file_uploader("PDF, TXT, PNG or JPEG · one invoice per file",
                                type=["pdf", "txt", "png", "jpg", "jpeg"], accept_multiple_files=True)
    files = [(f.name, f.getvalue()) for f in uploaded]

cache = st.session_state.setdefault("hybrid_results", {})
routes = st.session_state.setdefault("image_routes", {})
batch = []
for name, raw in files:
    key = (name.lower().split(".")[-1], hashlib.sha256(raw).digest())
    if key[0] in ("png", "jpg", "jpeg"):
        if key not in routes:
            routes[key] = classify(name, raw)
        method, value = routes[key]
    else:
        method, value = classify(name, raw)
    if method in ("Local", "Local OCR"):
        cache[key] = value
    batch.append((name, raw, key, method, value))

pending = {key for _, _, key, method, _ in batch if key not in cache and method != "Review"}
if files:
    st.caption(" · ".join(f"{label}: {sum(item[3] == label for item in batch)}"
                           for label in ("Local", "Local OCR", "AI text", "Vision", "Review")))
if pending:
    for name, _, key, method, value in batch:
        if method == "Vision" and key in pending and value:
            st.caption(f"{name} · {value}")
    st.info("Groq receives text for unfamiliar layouts and images for scans or photos. Keep this tab open to resume.")
    wait = math.ceil(st.session_state.get("invoice_retry_at", 0) - time.time())
    if wait > 0:
        st.warning(f"Wait {wait} seconds, then click below to resume.")
    if st.button(f"Process remaining files with Groq ({len(pending)})", disabled=not ready):
        if wait <= 0:
            process(batch, cache)
            if all(key in cache for key in pending):
                st.rerun()
    if not ready:
        st.warning("Groq credentials are required for the remaining files.")
elif files and all(item[3] in ("Local", "Local OCR") for item in batch):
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
    for row in rows:
        if row["issues"] != ["Duplicate"]:
            continue
        saved = db.execute(
            "SELECT po,total FROM invoices WHERE vendor=? AND ref=? AND decision='Approved'",
            (row["vendor"].strip().upper(), row["ref"].strip().upper())).fetchone()
        if saved and tuple(saved) == (row["po"], row["total"]):
            row["issues"] = ["Already approved"]
    section(2, "Batch review")
    a, b, c = st.columns(3)
    a.metric("Files processed", f"{len(rows)} / {len(batch)}")
    b.metric("Ready for approval", sum(not r["issues"] for r in rows) if complete else 0)
    c.metric("Needs review", sum(bool(r["issues"]) and r["issues"] != ["Already approved"] for r in rows) + len(batch) - len(rows))
    if not complete:
        st.caption("Finish extraction or remove unreadable files before approval so duplicates can be checked across the batch.")
    for i, row in enumerate(rows):
        status = ", ".join(row["issues"]) or ("Matched" if complete else "Pending full batch")
        with st.expander(f"{row['file']} · {row['method']} · {status}", expanded=not row["issues"]):
            invoice_fields(row)
            if row["method"] == "Local OCR":
                st.caption("Check the recognized fields against the image before approving.")
            if row["issues"] == ["Already approved"]:
                st.success("Already in the approved ledger. No further action needed.")
            elif row["issues"]:
                st.write("Check the original document and resolve the discrepancy before approval.")
            elif st.button("Approve invoice", key=f"approve_{i}", type="primary", disabled=not complete):
                try:
                    approve(db, row)
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.warning("Invoice already recorded.")
    section(3, "Approved ledger")
    ledger = [dict(r) for r in db.execute("SELECT vendor,ref,po,total,decision FROM invoices ORDER BY id DESC")]
    if ledger:
        st.dataframe(ledger, hide_index=True, use_container_width=True, column_config={
            "vendor":"Supplier", "ref":"Invoice", "po":"Purchase order", "total":"Total USD", "decision":"Status"})
        st.download_button("Download approved invoices · Excel", export(db), "approved-invoices.xlsx")
    else:
        st.caption("Approved invoices will appear here for export to Excel.")
