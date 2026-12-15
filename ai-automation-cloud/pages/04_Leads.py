import streamlit as st
from storage import connect,DATA
from leads import read_email,extract,draft,save,approve

st.set_page_config(page_title="Sales inquiries")
from ai import setup,attempt
from sales_ai import qualify

ready=setup()
st.title("Fieldwork Studio · Sales inquiries")
uploaded=st.file_uploader("Import a plain-text email",type="eml")
try:message=read_email(uploaded.getvalue() if uploaded else (DATA/"inquiry.eml").read_bytes())
except (ValueError,UnicodeError) as e:st.error(str(e));st.stop()
text=st.text_area("Incoming inquiry",message,height=140,key="inquiry_"+str(uploaded.file_id if uploaded else "sample"))
fields=extract(text)
if st.button("Extract and score with Groq",disabled=not ready):
    result=attempt(qualify,text)
    if result:st.session_state.scored=(text,result)
if st.session_state.get("scored",(None,))[0]==text:
    fields,score,reason=st.session_state.scored[1]
    st.metric("Agency fit · AI estimate",f"{score}/100")
    st.write(reason)
st.subheader("Review extracted details")
with st.form("review_fields"):
    corrected={k:st.text_input(k.title(),v,key=k+str(hash((text,v)))) for k,v in fields.items()}
    use_ai=st.checkbox("Draft with Groq",value=ready,disabled=not ready)
    generate=st.form_submit_button("Prepare follow-up",type="primary")
if generate:
    try:st.session_state.proposal=(corrected,text,draft(corrected,use_ai))
    except Exception:st.error("Draft generation failed. Check your Groq settings or use local drafting.")
proposal=st.session_state.get("proposal")
if proposal and proposal[1]==text:
    fields,src,reply=proposal
    st.caption("Missing details · "+(", ".join(k for k,v in fields.items() if not v) or "None"))
    st.write(reply)
    if st.button("Save lead and draft"):
        try:
            with connect() as db:
                added=save(db,fields,src,reply)
                if added and st.session_state.get("scored",(None,))[0]==src:
                    with db:
                        db.execute("INSERT OR REPLACE INTO lead_scores VALUES(?,?,?)",(fields["email"].lower().strip(),score,reason))
            if added:st.success("Lead saved for review.")
            else:st.info("A lead already exists for this address. Its saved draft is preserved.")
        except ValueError as e:st.error(str(e))
with connect() as db:
    rows=list(db.execute("SELECT * FROM leads ORDER BY id DESC"))
    if rows:
        st.subheader("Review queue")
        row=st.selectbox("Saved lead",rows,format_func=lambda r:f"{r['email']} · {r['status']}")
        body=st.text_area("Follow-up for approval",row["draft"],key=f"edit_{row['id']}")
        if st.button("Approve follow-up"):
            try:approve(db,row["id"],body);st.rerun()
            except ValueError as e:st.error(str(e))
        if row["status"]=="Approved":st.download_button("Download approved reply",row["draft"],"approved-follow-up.txt")


        st.subheader("Local CRM")
        st.dataframe([dict(r) for r in db.execute("SELECT company,email,need,budget,timing,status,score,reason FROM leads LEFT JOIN lead_scores USING(email) ORDER BY score DESC")])

