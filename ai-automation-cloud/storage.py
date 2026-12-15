from contextlib import contextmanager
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "sample_data"

@contextmanager
def connect():
    import streamlit as st
    import tempfile
    if "workspace" not in st.session_state:
        st.session_state.workspace = tempfile.TemporaryDirectory()
    folder = Path(st.session_state.workspace.name)
    db = sqlite3.connect(folder / "operations.sqlite", timeout=8)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, request_key TEXT UNIQUE, question TEXT, summary TEXT, status TEXT DEFAULT 'Open');
    CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, code TEXT UNIQUE, client TEXT, slot TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY, vendor TEXT, ref TEXT, po TEXT, total TEXT, decision TEXT, note TEXT, UNIQUE(vendor,ref));
    CREATE TABLE IF NOT EXISTS lead_scores(email TEXT PRIMARY KEY, score INTEGER, reason TEXT);
    CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, email TEXT UNIQUE, company TEXT, need TEXT, budget TEXT, timing TEXT, inquiry TEXT, draft TEXT, status TEXT DEFAULT 'Draft');
    """)
    try:
        yield db
    finally:
        db.close()



