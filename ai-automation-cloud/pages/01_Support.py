import uuid
import streamlit as st
from ai import setup,attempt
from support import answer,handoff
from storage import connect
from search_docs import chat,documents

st.set_page_config(page_title="Retail support")
ready=setup()
st.title("Alder & Pine · Customer support")
live=st.toggle("Groq conversation",value=ready,disabled=not ready)
files=st.file_uploader("Additional policy PDFs · searchable text",type="pdf",accept_multiple_files=True)
docs=attempt(documents,files)
if docs is None:st.stop()
identity=(live,tuple((f.name,f.file_id) for f in files))
if st.session_state.get("library")!=identity or st.button("New conversation"):
    st.session_state.library=identity
    st.session_state.thread=[]
history=st.session_state.thread
if files:st.caption(f"{len(docs)-4} uploaded text passages indexed. Groq mode uses uploaded policies.")
if q:=st.chat_input("Ask about returns, delivery or refunds"):
    if live:
        response=attempt(chat,q,history,docs)
        if response is None:st.stop()
        body,sources=response
    else:
        hit=answer(q)
        body,sources=(hit[2],{hit[0]:hit[1]}) if hit else ("This needs agent review.",{})
    history.append(dict(question=q,answer=body,sources=sources,key=uuid.uuid4().hex))
for row in history:
    st.chat_message("user").write(row["question"])
    with st.chat_message("assistant"):
        st.write(row["answer"])
        for key,passage in row["sources"].items():
            with st.expander(key):st.text(passage)
if history and st.button("Send conversation to agent"):
    transcript="\n".join("Customer: "+x["question"]+"\nAssistant: "+x["answer"] for x in history)
    with connect() as db:
        ticket=attempt(handoff,db,history[-1]["key"],transcript,live)
        if ticket:st.success(f"Ticket #{ticket} created")
with st.expander("Agent queue"):
    with connect() as db:
        st.dataframe([dict(r) for r in db.execute("SELECT id,summary,question,status FROM tickets ORDER BY id DESC")])

