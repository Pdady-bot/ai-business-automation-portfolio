import streamlit as st

st.set_page_config(page_title="Business automation portfolio",layout="wide")
from ai import setup, attempt, ask
ready=setup()
st.title("Business automation portfolio")
st.write("Four working demos for the teams handling customer requests, appointments, invoices and new business.")
projects=[
    ("01_Support","Retail support","Find the policy behind a customer answer and route an exception to an agent."),
    ("02_Reception","Studio reception","Find an available appointment, book it, then move it using the confirmation code."),
    ("03_Invoices","Invoice review","Reconcile supplier invoices with purchase orders and export the approved ledger."),
    ("04_Leads","Sales inquiries","Turn an incoming email into a lead record and a follow-up ready for review.")]
for col,(page,title,detail) in zip(st.columns(2)*2,projects):
    with col.container(border=True):
        st.subheader(title);st.write(detail);st.page_link(f"pages/{page}.py",label=f"Open {title.lower()}")
st.caption("Fictional business data. Each browser session has its own temporary records.")

