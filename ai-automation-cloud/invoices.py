import csv
import io
import re
from collections import Counter
from decimal import Decimal
from openpyxl import Workbook
from pypdf import PdfReader
from storage import DATA

def purchase_orders():
    with (DATA/"purchase_orders.csv").open(encoding="utf-8-sig") as f:
        return {r["PO"]: r for r in csv.DictReader(f)}

def extract(name, content):
    if len(content)>8_000_000:
        raise ValueError("Use a file under 8 MB.")
    if name.lower().endswith(".pdf"):
        reader=PdfReader(io.BytesIO(content))
        if len(reader.pages)>12:
            raise ValueError("Use one invoice per file, up to 12 pages.")
        text="\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        text=content.decode("utf-8-sig")
    fields={}
    for key,label in [("vendor","Vendor"),("ref","Invoice"),("po","PO"),("total","Total USD")]:
        match=re.search(r"^\s*"+label+r"\s*:\s*([^\r\n]+)$",text,re.I|re.M)
        fields[key]=match[1].strip() if match else ""
    return fields

def identity(row):
    return row["vendor"].strip().upper(),row["ref"].strip().upper()

def review_batch(db, files, extractor=extract):
    orders=purchase_orders()
    rows=[]
    for name,content in files:
        try:
            row=extractor(name,content)
            issues=[]
        except Exception:
            row=dict.fromkeys(["vendor","ref","po","total"],"")
            issues=["Unreadable file"]
        rows.append(dict(row,file=name,issues=issues))
    seen=Counter(identity(r) for r in rows)
    for row in rows:
        issues=row["issues"]; vendor,ref=identity(row)
        if not all(row[k] for k in ("vendor","ref","po","total")):
            issues.append("Missing field")
        if vendor and ref and (seen[(vendor,ref)]>1 or db.execute("SELECT 1 FROM invoices WHERE vendor=? AND ref=?",(vendor,ref)).fetchone()):
            issues.append("Duplicate")
        order=orders.get(row["po"])
        if not order:
            issues.append("Unknown PO")
        elif order["Vendor"].upper()!=vendor:
            issues.append("Vendor mismatch")
        amount=row["total"].replace(",","").removeprefix("$")
        if not re.fullmatch(r"\d+(?:\.\d{1,2})?",amount):
            issues.append("Invalid amount")
        elif order and Decimal(amount)!=Decimal(order["AmountUSD"]):
            issues.append("Amount mismatch")
        return_amount = amount if re.fullmatch(r"\d+(?:\.\d{1,2})?",amount) else ""
        row["total"]=return_amount
    return rows

def approve(db,row):
    if row["issues"]:
        raise ValueError("Resolve the exception and re-upload before approval.")
    vendor,ref=identity(row)
    with db:
        db.execute("INSERT INTO invoices(vendor,ref,po,total,decision,note) VALUES(?,?,?,?,?,?)",(vendor,ref,row["po"],row["total"],"Approved",row["file"]))

def export(db):
    book=Workbook(); sheet=book.active;sheet.title="Approved invoices"
    sheet.append(["Vendor","Invoice","Purchase order","Amount (USD)","Decision"])
    for row in db.execute("SELECT vendor,ref,po,total,decision FROM invoices ORDER BY id"):
        sheet.append([*row[:3],float(row[3]),row[4]])
        for cell in sheet[sheet.max_row]:
            if cell.data_type=="f":cell.data_type="s"
        sheet.cell(sheet.max_row,4).number_format='"$"#,##0.00'
    sheet.freeze_panes="A2";sheet.auto_filter.ref=sheet.dimensions
    for col,width in zip("ABCDE",[28,20,20,20,16]):sheet.column_dimensions[col].width=width
    buffer=io.BytesIO(); book.save(buffer);return buffer.getvalue()

