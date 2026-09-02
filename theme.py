"""
theme.py
Centralized design system for the Intelligent RPA System — a dark,
Netflix-inspired cinematic theme (not a Netflix clone; original layout,
components, and branding).

This module only affects presentation. It injects global CSS once per page
load and exposes a few small HTML helper components (hero banner, page
header, footer). No business logic lives here, and no extra Python
packages are required — pure CSS/HTML rendered through st.markdown.
"""

import streamlit as st

# ---------------------------------------------------------------------------
# Design tokens (kept in one place so the palette is easy to tune later)
# ---------------------------------------------------------------------------
COLORS = {
    "bg_primary": "#0B0B0F",
    "bg_secondary": "#15151B",
    "bg_card": "#1C1C24",
    "accent": "#E50914",
    "text_primary": "#F5F5F7",
    "text_secondary": "#A0A0AB",
}


def inject_custom_css():
    """Inject the global stylesheet. Call once, right after st.set_page_config()."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@600;700;800&display=swap');

        :root {
            --bg-primary: #0B0B0F;
            --bg-secondary: #15151B;
            --bg-card: #1C1C24;
            --bg-card-hover: #23232D;
            --accent: #E50914;
            --accent-hover: #F6121D;
            --accent-gradient: linear-gradient(135deg, #E50914 0%, #B00610 100%);
            --secondary-gradient: linear-gradient(135deg, #6C3ADB 0%, #2A5CE0 100%);
            --text-primary: #F5F5F7;
            --text-secondary: #A0A0AB;
            --border-color: rgba(255,255,255,0.08);
            --radius-sm: 8px;
            --radius-md: 14px;
            --radius-lg: 20px;
            --shadow-card: 0 8px 24px rgba(0,0,0,0.45);
            --shadow-card-hover: 0 14px 32px rgba(229,9,20,0.20);
        }

        html, body, .stApp {
            background:
                radial-gradient(circle at 15% -10%, rgba(229,9,20,0.10) 0%, transparent 40%),
                radial-gradient(circle at 90% 0%, rgba(108,58,219,0.08) 0%, transparent 35%),
                var(--bg-primary) !important;
            font-family: 'Inter', -apple-system, 'Segoe UI', Roboto, sans-serif !important;
            color: var(--text-primary) !important;
        }

        h1, h2, h3, h4, h5, h6 {
            font-family: 'Poppins', 'Inter', -apple-system, sans-serif !important;
            color: var(--text-primary) !important;
            letter-spacing: -0.02em;
        }

        p, span, label, small { color: var(--text-secondary); }

        /* ---------------- Sidebar ---------------- */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #121218 0%, #0B0B0F 100%) !important;
            border-right: 1px solid var(--border-color);
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] p { color: var(--text-primary); }

        /* Sidebar radio rendered as nav "pills" */
        section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 4px; }
        section[data-testid="stSidebar"] div[role="radiogroup"] label {
            border-radius: var(--radius-sm);
            padding: 10px 14px !important;
            margin-bottom: 2px;
            border: 1px solid transparent;
            transition: all 0.2s ease;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
            background: var(--bg-card);
            border-color: var(--border-color);
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
            background: var(--accent-gradient) !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
            color: #fff !important;
            font-weight: 600;
        }

        /* ---------------- Buttons ---------------- */
        .stButton > button,
        .stDownloadButton > button,
        .stFormSubmitButton > button {
            border-radius: var(--radius-sm) !important;
            font-weight: 600 !important;
            border: 1px solid var(--border-color) !important;
            background: var(--bg-card) !important;
            color: var(--text-primary) !important;
            transition: all 0.2s ease !important;
            padding: 0.55rem 1.1rem !important;
        }
        .stButton > button:hover,
        .stDownloadButton > button:hover,
        .stFormSubmitButton > button:hover {
            transform: translateY(-2px);
            border-color: var(--accent) !important;
            box-shadow: 0 6px 18px rgba(229,9,20,0.25);
        }
        .stButton > button:active,
        .stFormSubmitButton > button:active { transform: translateY(0); }

        button[kind="primary"] {
            background: var(--accent-gradient) !important;
            border: none !important;
            color: #fff !important;
        }
        button[kind="primary"]:hover {
            box-shadow: 0 10px 24px rgba(229,9,20,0.4) !important;
        }

        /* ---------------- Inputs ---------------- */
        div[data-baseweb="input"],
        div[data-baseweb="textarea"],
        div[data-baseweb="select"] > div,
        div[data-baseweb="base-input"] {
            background: var(--bg-card) !important;
            border-radius: var(--radius-sm) !important;
            border: 1px solid var(--border-color) !important;
        }
        input, textarea { color: var(--text-primary) !important; }
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="textarea"]:focus-within {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 2px rgba(229,9,20,0.2) !important;
        }

        /* ---------------- Tabs ---------------- */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid var(--border-color);
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            border-radius: var(--radius-sm) var(--radius-sm) 0 0;
            padding: 10px 18px;
        }
        .stTabs [aria-selected="true"] {
            color: var(--text-primary) !important;
            border-bottom: 2px solid var(--accent) !important;
        }

        /* ---------------- Alerts / Info / Success / Error ---------------- */
        div[data-testid="stAlert"] {
            background: var(--bg-card) !important;
            border-radius: var(--radius-md) !important;
            border: 1px solid var(--border-color) !important;
            border-left: 4px solid var(--accent) !important;
        }

        /* ---------------- Expander ---------------- */
        div[data-testid="stExpander"] {
            background: var(--bg-card);
            border-radius: var(--radius-md) !important;
            border: 1px solid var(--border-color) !important;
            overflow: hidden;
        }

        /* ---------------- Metrics -> premium stat cards ---------------- */
        div[data-testid="stMetric"] {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-md);
            padding: 18px 20px 14px 20px;
            box-shadow: var(--shadow-card);
            transition: all 0.25s ease;
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-4px);
            border-color: var(--accent);
            box-shadow: var(--shadow-card-hover);
        }
        div[data-testid="stMetricLabel"] {
            color: var(--text-secondary) !important;
            text-transform: uppercase;
            font-size: 0.72rem !important;
            letter-spacing: 0.08em;
        }
        div[data-testid="stMetricValue"] {
            color: var(--text-primary) !important;
            font-weight: 800 !important;
        }

        /* ---------------- DataFrame ---------------- */
        div[data-testid="stDataFrame"] {
            border-radius: var(--radius-md);
            overflow: hidden;
            border: 1px solid var(--border-color);
        }

        /* ---------------- Bordered containers -> cards ---------------- */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: var(--radius-md) !important;
            border-color: var(--border-color) !important;
            background: var(--bg-card);
            transition: all 0.2s ease;
        }

        /* ---------------- Misc ---------------- */
        hr { border-color: var(--border-color) !important; }

        ::-webkit-scrollbar { width: 10px; height: 10px; }
        ::-webkit-scrollbar-track { background: var(--bg-primary); }
        ::-webkit-scrollbar-thumb { background: #333; border-radius: 10px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--accent); }

        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }

        /* ---------------- Custom components ---------------- */
        .hero-banner {
            background:
                linear-gradient(135deg, rgba(229,9,20,0.16), rgba(108,58,219,0.10)),
                var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: var(--radius-lg);
            padding: 52px 40px;
            margin-bottom: 24px;
            text-align: center;
        }
        .hero-banner h1 {
            font-size: 2.6rem;
            margin-bottom: 10px;
        }
        .hero-banner p {
            font-size: 1.05rem;
            max-width: 560px;
            margin: 0 auto;
            color: var(--text-secondary);
        }

        .page-header {
            display: flex;
            flex-direction: column;
            gap: 4px;
            padding: 20px 24px;
            margin-bottom: 20px;
            border-radius: var(--radius-md);
            background: linear-gradient(90deg, rgba(229,9,20,0.10), transparent 60%), var(--bg-secondary);
            border-left: 4px solid var(--accent);
            border-top: 1px solid var(--border-color);
            border-right: 1px solid var(--border-color);
            border-bottom: 1px solid var(--border-color);
        }
        .page-header h1 { font-size: 1.7rem; margin: 0; }
        .page-header p { margin: 0; font-size: 0.92rem; color: var(--text-secondary); }

        .app-footer {
            text-align: center;
            color: var(--text-secondary);
            font-size: 0.82rem;
            padding: 22px 0 6px 0;
            margin-top: 36px;
            border-top: 1px solid var(--border-color);
        }

        @media (max-width: 768px) {
            .hero-banner { padding: 34px 20px; }
            .hero-banner h1 { font-size: 1.9rem; }
            .page-header { padding: 16px 18px; }
            .page-header h1 { font-size: 1.35rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero_banner(title, subtitle):
    """Large centered banner used on the login/signup landing screen."""
    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_header(title, subtitle=""):
    """Compact left-aligned header used at the top of each in-app page."""
    subtitle_html = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div class="page-header">
            <h1>{title}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def app_footer():
    st.markdown(
        """
        <div class="app-footer">
            Intelligent RPA System &middot; Built with Python &amp; Streamlit &middot; MCA Project
        </div>
        """,
        unsafe_allow_html=True,
    )
