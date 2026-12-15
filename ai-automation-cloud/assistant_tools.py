"""Optional Groq services. Local workflows never require an API key."""
import json
import os
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen

def post(path, body, content_type):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        raise ValueError("Set GROQ_API_KEY to use this option.")
    import streamlit as st
    import time
    calls = [t for t in st.session_state.get("calls", []) if time.time()-t < 3600]
    if len(calls)>=20:
        st.warning("This demo session has reached its hourly AI allowance.")
        raise ValueError("Session limit")
    st.session_state.calls = calls + [time.time()]
    headers = {
        "Authorization": "Bearer " + key,
        "Content-Type": content_type,
        "Accept": "application/json",
        "User-Agent": "PdadyAutomation/1.0 (Streamlit)",
    }
    req = Request("https://api.groq.com/openai/v1/" + path, data=body, headers=headers)
    try:
        with urlopen(req, timeout=75) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code != 403:
            raise
        # Classify the rejection without publishing provider responses or credentials.
        body = exc.read(16384).lower()
        if b"1010" in body or b"cloudflare" in body or b"<html" in body:
            reason = "A web gateway denied the request. Check the hosting connection."
        elif b"model" in body and (b"blocked" in body or b"permission" in body):
            reason = "Check model permissions for the Groq project that issued the deployed key."
        elif b"project" in body or b"organization" in body:
            reason = "Check project and organization access for the deployed Groq key."
        else:
            reason = "The service denied this request without a recognized reason."
        st.error("Groq request - HTTP 403. " + reason)
        st.stop()

def compose(instruction, material):
    payload = {"model": os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
               "temperature": 0.15, "messages": [{"role":"system","content":instruction},
               {"role":"user","content":material}]}
    response = post("chat/completions", json.dumps(payload).encode(), "application/json")
    return response["choices"][0]["message"]["content"].strip()

def transcribe(wav):
    boundary = uuid.uuid4().hex
    prefix = (f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-large-v3-turbo\r\n'
              f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="request.wav"\r\nContent-Type: audio/wav\r\n\r\n')
    body = prefix.encode() + wav + f'\r\n--{boundary}--\r\n'.encode()
    return post("audio/transcriptions", body, "multipart/form-data; boundary=" + boundary)["text"]


    
