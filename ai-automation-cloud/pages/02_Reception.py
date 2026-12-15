import sqlite3
import streamlit as st
from storage import connect
from booking import available, business_date, interpret, reserve
from assistant_tools import transcribe

from studio_ui import banner, section, invoice_fields
from ai import setup,ask,attempt,speech

from datetime import date
ready=setup()
banner(1)
section(1, "Request a consultation")
st.caption("One-hour consultations · Lagos time · Monday to Friday")
with st.container(key="panel_request"):
    audio=st.audio_input("Record an appointment request (optional)")
    if audio and st.button("Transcribe recording with Groq"):
        transcript = attempt(transcribe, audio.getvalue())
        if transcript:
            st.session_state.request_text = transcript
        else:
            st.info("You can type the appointment request below.")
    request=st.text_input("Appointment request",value="Could I book Friday afternoon?",key="request_text")
    if st.button("Interpret request", type="primary"):
        try:
            day,period=interpret(request)
            if ready:
                result=attempt(ask,"Interpret a studio appointment in Lagos. Return date as YYYY-MM-DD or empty if uncertain, period as Morning, Afternoon or Any. Use the next future occurrence for weekdays.",{"today":date.today().isoformat(),"request":request})
                if result and result.get("date"):
                    day=date.fromisoformat(result["date"])
                    period=result.get("period","Any")
                    if period not in ["Morning","Afternoon","Any"]:period="Any"
            if day:
                st.session_state.reception_day=day;st.session_state.reception_period=period
            else:st.info("Select a date below, or specify a weekday, tomorrow, or YYYY-MM-DD.")
        except ValueError:st.error("That date is invalid.")
section(2, "Check availability")
left,right=st.columns(2)
day=left.date_input("Date",value=business_date(),key="reception_day")
period=right.selectbox("Time of day",["Any","Morning","Afternoon"],key="reception_period")
with connect() as db:slots=available(db,day,period)
if not slots:st.info("No openings for this selection. Try another weekday.")
else:
    offer="I can offer "+ " or ".join(s[-5:] for s in slots[:2])+" on "+day.strftime("%A, %d %B")+". Which time works for you?"
    st.info(offer)
    speech(offer)
    section(3, "Appointment details")
    action=st.radio("Action",["Book","Reschedule"],horizontal=True)
    with st.form("confirm"):
        slot=st.selectbox("Available start time",slots,format_func=lambda s:s.replace("T"," · "))
        client=st.text_input("Booking name")
        code=st.text_input("Original confirmation code") if action=="Reschedule" else None
        submit=st.form_submit_button("Confirm appointment",type="primary")
    if submit:
        try:
            if action=="Reschedule" and not code.strip():raise ValueError("Enter the original confirmation code.")
            with connect() as db:code=reserve(db,client,slot,code)
            st.session_state.booked=(client,code)
            st.session_state.confirmation=f"{client} · {slot.replace('T',' at ')} · confirmation {code}"
            st.rerun()
        except ValueError as e:st.error(str(e))
        except sqlite3.IntegrityError:st.warning("Another booking took that time. Choose another opening.")
if st.session_state.get("confirmation"):st.success(st.session_state.confirmation)


if st.session_state.get("booked"):
    speech(st.session_state.confirmation)
