"""Shared presentation for the portfolio. All HTML here is static or escaped."""
from html import escape
from urllib.parse import quote
from math import sin
import streamlit as st

PROJECTS = [
    ("Support", "Customer support", "Alder & Pine", "forum", "#79e4d3",
     "Answer questions from store policies, cite the source and send exceptions to an agent."),
    ("Reception", "Voice receptionist", "Linden Studio", "graphic_eq", "#c4acff",
     "Speak or type a request, find an opening and book or move a consultation."),
    ("Invoices", "Invoice review", "Meridian Supply", "receipt_long", "#ffca87",
     "Match invoices to purchase orders, flag discrepancies and export approved invoices."),
    ("Leads", "Lead qualification", "Fieldwork Studio", "contact_mail", "#92c5ff",
     "Score a sales enquiry, check the extracted details and prepare a personalised reply."),
]


def artwork(accent):
    paths = []
    for i in range(34):
        pts = " ".join(f"{x},{142 + (i-17)*4 + 56*sin(x/88+i*.081) + 21*sin(x/51-i*.055):.1f}"
                       for x in range(-5, 611, 5))
        paths.append(f'<polyline points="{pts}" opacity="{.18+i*.017:.2f}"/>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300">
    <defs><linearGradient id="g"><stop stop-color="#8274ff" stop-opacity="0"/>
    <stop offset=".46" stop-color="#958aff"/><stop offset="1" stop-color="{accent}"/></linearGradient></defs>
    <g fill="none" stroke="url(#g)" stroke-width="1.2">{''.join(paths)}</g></svg>"""
    return 'data:image/svg+xml,' + quote(svg, safe='')


def style():
    st.html("""<style>
    .stMainBlockContainer,[data-testid="stMainBlockContainer"]{max-width:1190px;padding:4.7rem 3.5rem 6rem}
    [data-testid="stAppViewContainer"]{--edge:color-mix(in srgb,currentColor 14%,transparent)}
    [data-testid="stSidebar"]{border-right:1px solid var(--edge)}
    [data-testid="stSidebarUserContent"]{padding-top:1.25rem}
    .brand{display:flex;align-items:center;gap:12px;font-size:21px;font-weight:750;letter-spacing:-.8px;margin-bottom:20px}
    .brand b{background:linear-gradient(135deg,#8ff3db,#ad9bff);color:#111630;display:grid;place-items:center;
      width:36px;height:36px;border-radius:11px;font:900 22px system-ui}
    .eyebrow{font-size:11px;letter-spacing:.15em;font-weight:700;text-transform:uppercase;opacity:.74}
    .banner{isolation:isolate;background:radial-gradient(ellipse at 93% 30%,#37306b,transparent 62%),#141831;
      position:relative;overflow:hidden;border:1px solid #393c64;border-radius:22px;padding:clamp(24px,4vw,48px);margin-bottom:6px}
    .banner:after{content:"";position:absolute;inset:0;background:var(--art) right center / 57% auto no-repeat;z-index:-1}
    .banner .eyebrow{color:var(--tone);opacity:1}
    .banner h1{font-weight:700; font-family:inherit;font-size:clamp(32px,3.6vw,52px);
      line-height:1.06;color:#fafaff;letter-spacing:-.045em;padding:14px 0!important;margin:0}
    .banner p{font-size:16px;color:#ced2ec;line-height:1.55;max-width:55%;margin:0}
    .banner em{color:var(--tone);font-style:normal}
    .section{font-weight:680;font-size:21px;letter-spacing:-.55px;display:flex;align-items:center;gap:12px;margin:12px 0 0}
    .section span{font:600 12px monospace;opacity:.68}
    [data-testid="stForm"],[data-testid="stMetric"],[class*="st-key-panel_"]{
      border:1px solid var(--edge);background:color-mix(in srgb,currentColor 3%,transparent);border-radius:18px;padding:22px}
    [data-testid="stMetric"]{padding:16px 20px}
    [data-testid="stMetricValue"]{letter-spacing:-.045em;font-weight:650}
    [data-testid="stChatMessage"]{border-radius:16px;padding:18px}
    [data-testid="stExpander"] details{border-radius:14px;overflow:hidden}
    [data-testid="stPageLink"] a{border-radius:10px;padding:10px 12px}
    [data-testid="stPageLink"] a[aria-current="page"]{background:#968aff25}
    [data-testid="stMain"] [data-testid="stPageLink"] a{background:#9386ff20;border:1px solid #998cff4d}
    [data-testid="stMain"] [data-testid="stPageLink"] a:hover{background:#9386ff38}
    [data-testid="stMain"] button:not([role="switch"]){border-radius:10px;font-weight:600}
    [data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
      background:#6655d9!important;color:white!important;border:1px solid #978cff!important}
    [data-testid="stMain"] h2,[data-testid="stMain"] h3{letter-spacing:-.035em}
    .project{display:flex;align-items:center;gap:12px}
    .project i{width:10px;height:10px;background:var(--tone);box-shadow:0 0 0 5px color-mix(in srgb,var(--tone) 16%,transparent);border-radius:50%;margin-left:5px}
    .project-copy{min-height:5em;line-height:1.55;opacity:.85}
    .fields{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:18px;padding:12px 0 18px}
    .fields strong{display:block;overflow-wrap:anywhere;font-size:17px;margin-top:6px}
    @media(max-width:850px){
      .stMainBlockContainer,[data-testid="stMainBlockContainer"]{padding:4.4rem 1rem 6rem}
      .banner p{max-width:100%}.banner:after{opacity:.25;background-size:cover}
      .fields{grid-template-columns:1fr 1fr}.project-copy{min-height:0}
      [class*="st-key-panel_"],[data-testid="stForm"]{padding:16px}
    }
    </style>""")


def banner(index=None):
    if index is None:
        label, title, tone = "Pdady   /   Interactive portfolio", "AI for everyday<br><em>business tasks</em>", "#8ee9dc"
        detail = "Try four working demos, from answering a customer to approving an invoice."
    else:
        _, title, label, _, tone, detail = PROJECTS[index]
        label = f"0{index+1} &nbsp; / &nbsp; {escape(label)}"
    st.html(f"""<div class="banner" style="--tone:{tone};--art:url('{artwork(tone)}')">
    <div class="eyebrow">{label}</div><h1>{title}</h1><p>{detail}</p></div>""")


def section(number, title):
    st.html(f'<div class="section"><span>{number:02}</span>{escape(title)}</div>')


def invoice_fields(row):
    cells = []
    for key, label in [('vendor','Supplier'), ('ref','Invoice'), ('po','Order'), ('total','Total USD')]:
        value = str(row.get(key) or '—')
        cells.append(f'<div><span class="eyebrow">{label}</span><strong>{escape(value)}</strong></div>')
    st.html('<div class="fields">' + ''.join(cells) + '</div>')
