import uuid
import streamlit as st
from ai import setup,attempt
from support import answer,handoff
from storage import connect
from search_docs import chat,documents

from studio_ui import banner, section, invoice_fields
ready=setup()
banner(0)
section(1, "Conversation settings")
live=st.toggle("Groq conversation",value=ready,disabled=not ready)
with st.expander("Add store policies"):
    files=st.file_uploader("Additional policy PDFs · searchable text",type="pdf",accept_multiple_files=True)
docs=attempt(documents,files)
if docs is None:st.stop()
identity=(live,tuple((f.name,f.file_id) for f in files))
if st.session_state.get("library")!=identity or st.button("New conversation"):
    st.session_state.library=identity
    st.session_state.thread=[]
history=st.session_state.thread
if files:st.caption(f"{len(docs)-4} uploaded text passages indexed. Groq mode uses uploaded policies.")
section(2, "Customer conversation")
if q:=st.chat_input("Ask about returns, delivery or refunds"):
    if live:
        response=attempt(chat,q,history,docs)
        if response is None:st.stop()
        body,sources=response
    else:
        hit=answer(q)
        body,sources=(hit[2],{hit[0]:hit[1]}) if hit else ("This needs agent review.",{})
    history.append(dict(question=q,answer=body,sources=sources,key=uuid.uuid4().hex))
if not history:
    with st.container(key="panel_welcome"):
        st.markdown("**How can I help today?**")
        st.write("Ask about returns, delivery or refunds in the message box below.")
        st.caption("Try asking “Can I return shoes I bought two weeks ago?”")
for row in history:
    st.chat_message("user", avatar=":material/person:").write(row["question"])
    with st.chat_message("assistant", avatar=":material/support_agent:"):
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
        tickets = list(db.execute("SELECT id,summary,question,status FROM tickets ORDER BY id DESC"))
        if not tickets:
            st.caption("Conversations sent for review will appear here.")
        for ticket in tickets:
            with st.container(key=f"panel_ticket_{ticket['id']}"):
                st.markdown(f"**Ticket #{ticket['id']}** · {ticket['status']}")
                st.write(ticket["summary"])
                st.text(ticket["question"])

