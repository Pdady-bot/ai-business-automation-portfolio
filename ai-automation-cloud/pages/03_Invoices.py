import sqlite3
import streamlit as st
from storage import DATA,connect
from invoices import review_batch,approve,export

st.set_page_config(page_title="Invoice review",layout="wide")
from ai import setup,invoice_ai,attempt
ready=setup()
st.title("Meridian Supply · Invoice review")
st.caption("USD purchase-order reconciliation")
mode=st.radio("Invoice source",["Sample batch","Upload files"],horizontal=True)
if mode=="Sample batch":
    files=[(f.name,f.read_bytes()) for f in sorted((DATA/"invoices").glob("*.pdf"))]
else:
    uploaded=st.file_uploader("Invoices · text-based PDF or labeled TXT",type=["pdf","txt","png","jpg","jpeg"],accept_multiple_files=True)
    files=[(f.name,f.getvalue()) for f in uploaded]
vision=st.toggle("Groq vision · read scans and varied layouts",value=False,disabled=not ready)
if vision:
    import hashlib
    batch=tuple((n,hashlib.sha256(b).hexdigest()) for n,b in files)
    if st.button("Extract invoice fields with Groq") and files:
        parsed=[]
        for name,raw in files:
            result=attempt(invoice_ai,name,raw)
            if result is None:
                st.warning("Check USD currency, image quality and the four-page file limit.")
                st.stop()
            parsed.append(result)
        st.session_state.readings=(batch,parsed)
    if st.session_state.get("readings",(None,))[0]!=batch:
        st.stop()
    parsed=st.session_state.readings[1]
    files=[(name,dict(row)) for (name,_),row in zip(files,parsed)]
with connect() as db:
    rows=review_batch(db,files,lambda name,row:row) if vision else review_batch(db,files)
    a,b,c=st.columns(3)
    a.metric("Files",len(rows));b.metric("Ready for approval",sum(not r["issues"] for r in rows));c.metric("Needs review",sum(bool(r["issues"]) for r in rows))
    for i,row in enumerate(rows):
        with st.expander(row["file"]+" · "+(", ".join(row["issues"]) or "Matched"),expanded=not row["issues"]):
            st.write({k:row[k] for k in ["vendor","ref","po","total"]})
            if row["issues"]:st.write("Review with supplier, correct the source and resubmit.")
            elif st.button("Approve invoice",key=f"approve_{i}"):
                try:approve(db,row);st.rerun()
                except sqlite3.IntegrityError:st.warning("Invoice already recorded.")
    st.subheader("Approved ledger")
    st.dataframe([dict(r) for r in db.execute("SELECT vendor,ref,po,total,decision FROM invoices ORDER BY id DESC")])
    st.download_button("Download approved invoices · Excel",export(db),"approved-invoices.xlsx")

