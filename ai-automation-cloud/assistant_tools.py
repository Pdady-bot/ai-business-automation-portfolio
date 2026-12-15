"""Optional Groq services. Local workflows never require an API key."""
import json
import os
import uuid
from urllib.request import Request, urlopen

def post(path, body, content_type):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise ValueError("Set GROQ_API_KEY to use this option.")
    import streamlit as st
    import time
    calls = [t for t in st.session_state.get("calls", []) if time.time()-t < 3600]
    if len(calls)>=20:
        st.warning("This demo session has reached its hourly AI allowance.")
        raise ValueError("Session limit")
    st.session_state.calls = calls + [time.time()]
    req = Request("https://api.groq.com/openai/v1/" + path, data=body,
                  headers={"Authorization": "Bearer " + key, "Content-Type": content_type})
    with urlopen(req, timeout=75) as response:
        return json.load(response)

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

