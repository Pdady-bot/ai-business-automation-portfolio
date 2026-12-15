# AI and business automation

Four interactive Streamlit demos with fictional business records. Each session gets separate temporary storage.

- **Support** — Ask about returns, review the policy citations and escalate a special case.
- **Reception** — Request Friday afternoon, book a slot and use the confirmation code to reschedule.
- **Invoices** — Inspect a duplicate pair and a price discrepancy, then export approved invoices to Excel.
- **Leads** — Review a sample inquiry and approve a follow-up for download.

## Deploy

Use app.py as the Streamlit Community Cloud entry point with Python 3.12. Add GROQ_API_KEY in Advanced settings under Secrets. The default GROQ_MODEL is qwen/qwen3.8-27b. Keep credentials outside the repository. AI features use the owner's Groq quota. The app allows 20 requests per session per rolling hour. A new session resets this limit. Use fictional inputs only. Calendar and Gmail connections are reserved for the private version.
