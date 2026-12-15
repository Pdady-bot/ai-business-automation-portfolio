# Pdady Automation

**[Launch the live demo →](https://pdady-ai-automation.streamlit.app/)**

Four interactive Python apps for customer support, appointment scheduling, invoice review and sales qualification. Try a customer conversation, move a booking, reconcile a batch of invoices or turn an enquiry into a follow-up draft.

The apps share a dark indigo dashboard, responsive layouts and sidebar navigation. Each demo shows the information a person needs to review before taking the next step.

> **Use fictional data only.** Each browser session has its own temporary records. Refreshing the page can clear your work. AI features send relevant inputs to Groq.

## Explore the demos

| Open a demo | What to try | What to look for |
| --- | --- | --- |
| [Customer support](https://pdady-ai-automation.streamlit.app/Support) · Alder & Pine | Ask about returning unused shoes, then ask what changes if you wore them twice. | A contextual answer with an expandable policy citation. |
| [Voice receptionist](https://pdady-ai-automation.streamlit.app/Reception) · Linden Studio | Say or type “Could I book Friday afternoon?” | Available times, a confirmation code and an option to reschedule. |
| [Invoice review](https://pdady-ai-automation.streamlit.app/Invoices) · Meridian Supply | Open the sample batch and approve the matched invoice. | One matched invoice, an amount mismatch and a duplicate pair. |
| [Lead qualification](https://pdady-ai-automation.streamlit.app/Leads) · Fieldwork Studio | Score an enquiry and prepare a reply. | A score out of 100, an explanation, editable fields and a draft for approval. |

## Start with the invoice demo

The sample batch runs locally without a Groq request. In a fresh session, open [Invoice review](https://pdady-ai-automation.streamlit.app/Invoices) and select **Sample batch**.

1. Check the four results. One should be ready for approval and three should need review.
2. Open the matched Juniper Print invoice. Compare **JP-104**, **PO-401** and **$840.00** with the extracted fields.
3. Select **Approve invoice**. The status changes to **Already approved** and the ledger gains one entry.
4. Download the approved ledger as an Excel workbook.

For your own fictional examples, upload one USD invoice per PDF, TXT, PNG or JPEG file. The app tries local parsing for labelled text and Tesseract OCR for supported images. Unfamiliar text layouts can use Groq text extraction. Scans and images that local OCR cannot verify can use Groq Vision.

The app checks vendor, purchase order, amount and duplicate invoice references. It holds approval until the batch is complete so it can check for duplicates across files. If Groq rate-limits a batch, keep the tab open to resume with completed results preserved.

## More workflows to try

### Customer support

Upload a searchable policy PDF with Groq conversation enabled. Ask a question and expand the citation to inspect the source passage. The app ranks passages locally and includes relevant excerpts and recent conversation turns in the AI request.

For an exception, select **Send conversation to agent**. Open the agent queue to review the ticket summary and transcript. The queue is part of the demo.

### Voice receptionist

Record a request and transcribe it with Whisper, or type the request directly. Select **Interpret request**, review the date and listen to the suggested times. Consultations last one hour on weekdays in Lagos time.

Book a slot using a fictional name. Keep the confirmation code, choose **Reschedule** and move the booking to another opening. The original slot becomes available again. Bookings use the session calendar.

### Lead qualification

Paste an enquiry or import a plain-text email as an EML file. Compare these two fictional prospects.

> We receive 500 customer enquiries daily at BrightPath Logistics. We need to automate support and scheduling, have an $8,000 budget and want to start within two weeks. Contact daniel@example.com.

> I am exploring chatbots for next year. I have no business and no budget yet. Can you build one for free? Contact mike@example.com.

Review the extracted company, email, need, budget and timing. The agency-fit score is an estimate. It helps prioritise enquiries and does not predict a sale.

Prepare a Fieldwork Studio follow-up, save the lead and review the draft in the sales pipeline. Saving the same email again preserves the existing draft. Approved replies are available as text downloads. The public app does not send email.

If Groq returns HTTP 429 during lead scoring or drafting, the app can use a local rules estimate or a template reply. The interface identifies the fallback.

## Technology

| Layer | Implementation |
| --- | --- |
| Interface | Python, Streamlit, shared CSS and custom SVG artwork |
| AI | Groq chat and vision, Whisper transcription, browser speech synthesis |
| Documents | pypdf, pypdfium2, Pillow and optional Tesseract OCR |
| Records and exports | Session-specific SQLite databases and openpyxl Excel exports |

## Run locally

Use Python 3.12. From the repository root, create and activate a virtual environment, then run the following commands.

```bash
python -m pip install -r ai-automation-cloud/requirements.txt
python -m streamlit run ai-automation-cloud/app.py
```

The sample invoice batch and manual workflows work without an API key. For local image OCR, install Tesseract with English language data and ensure the `tesseract` executable is on your PATH. If OCR is unavailable or uncertain, the app offers Vision for supported images.

To enable AI features, set `GROQ_API_KEY` in your environment or in a private `.streamlit/secrets.toml`. The optional `GROQ_MODEL` setting overrides the default model. Choose a model with image support for Vision.

```toml
GROQ_API_KEY = "replace-with-your-own-key"
GROQ_MODEL = "qwen/qwen3.8-27b"
```

**Never commit API keys or secrets files.** The public theme belongs in `.streamlit/config.toml`.

## Deploy on Streamlit Community Cloud

- **Repository** — `Pdady-bot/ai-business-automation-portfolio`
- **Branch** — `main`
- **Entry point** — `ai-automation-cloud/app.py`
- **Python dependencies** — `ai-automation-cloud/requirements.txt`
- **System packages** — `packages.txt` at the repository root for Tesseract and English language data
- **Theme** — `.streamlit/config.toml` at the repository root

Add the Groq settings in the app’s Secrets panel. AI calls use the deployment owner’s quota. The demo allows 20 AI requests per session per rolling hour. Groq can apply additional limits.

This portfolio uses fictional businesses and temporary data. It does not connect to live customer inboxes, external calendars or payment systems.
