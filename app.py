import streamlit as st

from duck_code_academy.ui.admin import render as admin_page
from duck_code_academy.ui.public import courses, home, request_admission

st.set_page_config(
    page_title="Duck_Code Academy",
    page_icon="🦆",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { --gold: #d8ad53; }
    .stApp { background: #0b0b0c; color: #f6f3eb; }
    [data-testid="stSidebar"] { background: #121213; border-right: 1px solid #3a3020; }
    h1, h2, h3 { color: #e2bd69; }
    [data-testid="stMetricValue"] { color: #e2bd69; }
    div[data-testid="stForm"] { border-color: #4a3b20; }
    .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
        background: #d8ad53; color: #111; border: 0; font-weight: 700;
    }
    @media (prefers-reduced-motion: no-preference) {
        section.main > div { animation: academy-enter 180ms ease-out; }
        @keyframes academy-enter { from { opacity: .82; } to { opacity: 1; } }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

page = st.navigation(
    {
        "Academy": [
            st.Page(home, title="Home", icon="🏠", default=True),
            st.Page(courses, title="Courses", icon="📚"),
            st.Page(request_admission, title="Request information", icon="✉️"),
        ],
        "Administration": [st.Page(admin_page, title="Administrator dashboard", icon="🔐")],
    },
    position="sidebar",
)
page.run()
