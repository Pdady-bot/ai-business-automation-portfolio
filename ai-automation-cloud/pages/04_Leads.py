import re
import streamlit as st
from storage import connect,DATA
from leads import local_fit,read_email,extract,draft,save,approve

from studio_ui import banner, section, invoice_fields
from ai import setup,attempt
from sales_ai import qualify

ready=setup()
banner(3)
section(1, "Incoming enquiry")
with st.expander("Import an email"):
    uploaded=st.file_uploader("Import a plain-text email",type="eml")
try:message=read_email(uploaded.getvalue() if uploaded else (DATA/"inquiry.eml").read_bytes())
except (ValueError,UnicodeError) as e:st.error(str(e));st.stop()
text=st.text_area("Incoming inquiry",message,height=160,key="inquiry_"+str(uploaded.file_id if uploaded else "sample"))
fields=extract(text)
if st.button("Extract and score with Groq",type="primary",disabled=not ready):
    st.session_state.pop("proposal_v2", None)
    def fallback(message):
        st.session_state.fit_source = "Local rules estimate"
        return local_fit(message)
    st.session_state.fit_source = "AI estimate"
    st.session_state.pop("scored", None)
    result = attempt(qualify, text, on_limit=fallback)
    if result:
        st.session_state.scored = (text, result)
if st.session_state.get("scored",(None,))[0]==text:
    fields,score,reason=st.session_state.scored[1]
    st.metric("Agency fit · " + st.session_state.get("fit_source", "AI estimate"),f"{score}/100")
    st.progress(score / 100)
    st.write(reason)
# Retain explicit negatives even if the model returns empty strings.
source = text.replace(chr(8217), "'")
no_business = re.search(r"\b(?:no business|(?:don't|do not) have (?:a )?(?:business|company))\b", source, re.I)
no_budget = re.search(r"\b(?:no budget|(?:don't|do not) have (?:a business or )?(?:a )?budget|without a budget)\b", source, re.I)
fields = fields.copy()
if no_budget and not fields["budget"]:
    fields["budget"] = "No budget stated for paid work"
section(2, "Review lead details")
with st.form("review_fields"):
    corrected = {}
    for keys in [("email","company"), ("need",), ("budget","timing")]:
        for col, k in zip(st.columns(len(keys)), keys):
            v = fields[k]
            corrected[k] = col.text_input(k.title(), v, key=k+str(hash((text,v))))
    use_ai=st.checkbox("Draft with Groq",value=ready,disabled=not ready)
    generate=st.form_submit_button("Prepare follow-up",type="primary")
if generate:
    st.session_state.pop("proposal_v2", None)
    def local_reply(fields, use_ai):
        st.info("Prepared a local draft for review.")
        return draft(fields)
    budget = corrected["budget"].strip().casefold()
    if budget in {"no budget stated for paid work", "no budget", "no budget yet", "free", "$0", "0"} or (no_budget and not budget):
        # Use the reviewed budget status directly, even with an older draft helper.
        topic = "your chatbot idea" if "chatbot" in corrected["need"].lower() else "your project"
        timing = " next year" if corrected["timing"].strip().lower() == "next year" else ""
        reply = (
            f"Hello,\n\nThanks for sharing {topic}. I understand you don't have a budget "
            f"for paid work right now. If you revisit the idea{timing}, feel free to tell us "
            "what you'd like to automate.\n\nBest regards,\nFieldwork Studio"
        )
        st.info("Prepared a local reply for an enquiry without a budget.")
    else:
        reply = attempt(draft, corrected, use_ai, on_limit=local_reply)
    if reply:
        st.session_state.proposal_v2 = (corrected, text, reply)
proposal=st.session_state.get("proposal_v2")
if proposal and proposal[1]==text and proposal[0]==corrected:
    section(3, "Follow-up draft")
    fields,src,reply=proposal
    st.caption("Missing details · "+(", ".join(k for k,v in fields.items() if not v and not (k == "company" and no_business)) or "None"))
    with st.container(key="panel_reply"):
        st.write(reply)
    if st.button("Save lead and draft",type="primary"):
        try:
            with connect() as db:
                added=save(db,fields,src,reply)
                if added and st.session_state.get("scored",(None,))[0]==src:
                    with db:
                        db.execute("INSERT OR REPLACE INTO lead_scores VALUES(?,?,?)",(fields["email"].lower().strip(),score,st.session_state.get("fit_source","AI estimate")+" - "+reason))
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


        st.subheader("Lead pipeline")
        st.dataframe([dict(r) for r in db.execute("SELECT company,email,need,budget,timing,status,score,reason FROM leads LEFT JOIN lead_scores USING(email) ORDER BY score DESC")])

