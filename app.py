
import streamlit as st
import json
import pandas as pd

from utils.data_loader import (
    load_pipeline_ranking,
    load_pipeline_results
)


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="PromoGen AI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# CUSTOM THEME
# ==========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: #F7F8FC;
}

/* Hide default Streamlit menu and footer */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

/* Sidebar background */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #17152E 0%,
        #242044 100%
    );
}

/* Sidebar text */

[data-testid="stSidebar"] * {
    color: #FFFFFF;
}

/* Sidebar navigation */

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 9px;
    padding: 8px 10px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background-color: #39345F;
}

/* Main headings */

.main-heading {
    font-size: 34px;
    font-weight: 800;
    color: #252044;
    margin-bottom: 5px;
}

.main-subtitle {
    font-size: 14px;
    color: #85849A;
    margin-bottom: 25px;
}

/* Metric cards */

.metric-card {
    background: #FFFFFF;
    padding: 22px;
    border-radius: 15px;
    border: 1px solid #EAE9F2;
    box-shadow: 0 4px 15px rgba(35, 28, 75, 0.04);
}

.metric-label {
    color: #85849A;
    font-size: 13px;
}

.metric-value {
    color: #252044;
    font-size: 30px;
    font-weight: 800;
    margin-top: 8px;
}

/* Section headings */

.section-heading {
    color: #282443;
    font-size: 21px;
    font-weight: 700;
    margin-top: 25px;
    margin-bottom: 15px;
}

/* Buttons */

.stButton > button {
    border-radius: 9px;
    font-weight: 600;
}

/* Download buttons */

.stDownloadButton > button {
    border-radius: 9px;
    font-weight: 600;
}

/* Tables */

[data-testid="stDataFrame"] {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# LOAD CURRENT PIPELINE DATA
# ==========================================================

ranking = pd.DataFrame()
results = []

ranking_error = None
results_error = None


# Load the latest pipeline CSV ranking.

try:
    ranking = load_pipeline_ranking()

except Exception as error:
    ranking_error = str(error)


# Load the latest pipeline JSON results.

try:
    results = load_pipeline_results()

except Exception as error:
    results_error = str(error)


# ==========================================================
# SIDEBAR BRANDING AND NAVIGATION
# ==========================================================

with st.sidebar:

    # ------------------------------------------
    # BRANDING
    # ------------------------------------------

    st.html("""
    <div style="
        padding: 12px 0 18px 0;
        background: transparent;
        font-family: Inter, sans-serif;
    ">

        <div style="
            font-size: 27px;
            font-weight: 800;
            color: #FFFFFF;
            white-space: nowrap;
        ">
            🎬 PromoGen
            <span style="color: #B39AFF;">AI</span>
        </div>

        <div style="
            font-size: 11px;
            letter-spacing: 1px;
            color: #C4BEDF;
            margin-top: 5px;
        ">
            MICRODRAMA PROMO DISCOVERY
        </div>

    </div>
    """)

    st.markdown("---")

    # ------------------------------------------
    # NAVIGATION
    # ------------------------------------------

    st.markdown("### Navigation")

    selected_page = st.radio(
        "Select a page",
        [
            "Dashboard",
            "Promo Recommendations",
            "Episode Explorer",
            "Upload Screenplay",
            "About Project"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    # ------------------------------------------
    # EXPORT RESULTS
    # ------------------------------------------

    st.markdown("### 📥 Export Results")

    # CSV DOWNLOAD

    if ranking_error:

        st.warning(
            "Ranking CSV is not available. "
            "Run the pipeline to generate it."
        )

    else:

        st.download_button(
            label="Download Ranking CSV",
            data=ranking.to_csv(index=False),
            file_name="promogen_pipeline_ranking.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=ranking.empty
        )

    # JSON DOWNLOAD

    if results_error:

        st.warning(
            "Pipeline JSON results are not available."
        )

    else:

        st.download_button(
            label="Download Analysis JSON",
            data=json.dumps(
                results,
                indent=2,
                ensure_ascii=False
            ),
            file_name="promogen_pipeline_results.json",
            mime="application/json",
            use_container_width=True,
            disabled=not results
        )

    st.markdown("---")

    # ------------------------------------------
    # SIDEBAR FOOTER
    # ------------------------------------------

    st.caption(
        "PromoGen AI | Prototype v2.0"
    )


# ==========================================================
# PAGE ROUTING
# ==========================================================

if selected_page == "Dashboard":

    from pages.dashboard import render_dashboard

    render_dashboard()


elif selected_page == "Promo Recommendations":

    from pages.recommendations import render_recommendations

    render_recommendations()


elif selected_page == "Episode Explorer":

    from pages.episode_explorer import render_episode_explorer

    render_episode_explorer()


elif selected_page == "Upload Screenplay":

    from pages.upload_screenplay import render_upload_screenplay

    render_upload_screenplay()


elif selected_page == "About Project":

    from pages.about import render_about

    render_about()
