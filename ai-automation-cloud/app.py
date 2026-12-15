import streamlit as st
from studio_ui import PROJECTS, style, banner, section

st.set_page_config(page_title="Pdady | AI automation", layout="wide", page_icon=":material/hub:")


def home():
    banner()
    section(1, "Choose a demo")
    for start in (0, 2):
        for i, col in enumerate(st.columns(2), start):
            _, name, company, icon, tone, detail = PROJECTS[i]
            with col.container(key=f"panel_{i}"):
                st.html(f'<div class="project" style="--tone:{tone}"><i></i><span class="eyebrow">{company}</span></div>')
                st.subheader(name, anchor=False)
                st.html(f'<div class="project-copy">{detail}</div>')
                st.page_link(pages[i+1], label="Open demo", icon=f":material/{icon}:", use_container_width=True)
    st.caption("Each demo uses temporary records in this browser session. Refreshing can clear your work.")


pages = [st.Page(home, title="Overview", icon=":material/grid_view:", default=True)]
for i, (slug, title, _, icon, _, _) in enumerate(PROJECTS, 1):
    pages.append(st.Page(f"pages/{i:02}_{slug}.py", title=title, icon=f":material/{icon}:", url_path=slug))
current = st.navigation(pages, position="hidden")
style()
with st.sidebar:
    st.html('<div class="brand"><b>P</b>Pdady Automation</div>')
    st.page_link(pages[0], use_container_width=True)
    st.html('<div class="eyebrow">Business demos</div>')
    for page in pages[1:]:
        st.page_link(page, use_container_width=True)
    st.divider()
    st.caption("Use fictional data only. AI features send inputs to Groq. Records last for this session.")
current.run()
