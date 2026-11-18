
import streamlit as st

from utils.data_loader import load_pipeline_ranking


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def get_evaluation_status():
    """
    Read the latest pipeline ranking and identify
    whether candidates were evaluated using heuristic
    scoring or hybrid Gemini evaluation.
    """

    try:
        ranking = load_pipeline_ranking()

        if ranking.empty:
            return "No Results Available", "No pipeline results have been generated yet."

        if "Evaluation Status" not in ranking.columns:
            return "Status Unknown", "Evaluation status is not available."

        statuses = (
            ranking["Evaluation Status"]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
            .tolist()
        )

        if not statuses:
            return "Status Unknown", "No evaluation status was found."

        if all(status.lower() == "heuristic only" for status in statuses):
            return (
                "Heuristic Only",
                "The current pipeline uses rule-based heuristic scoring. "
                "Gemini evaluation is not enabled in the latest run."
            )

        if all("hybrid" in status.lower() for status in statuses):
            return (
                "Hybrid Evaluation",
                "The latest pipeline results include heuristic and Gemini evaluation."
            )

        return (
            "Mixed Evaluation",
            "The latest results contain more than one evaluation mode."
        )

    except Exception:
        return (
            "Results Not Found",
            "Run the PromoGen AI pipeline to generate evaluation results."
        )


# ==========================================================
# MAIN ABOUT PAGE
# ==========================================================

def render_about():

    # ------------------------------------------
    # PAGE HEADER
    # ------------------------------------------

    st.markdown(
        '<div class="main-heading">ℹ️ About PromoGen AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-subtitle">'
        'Learn about the technology and intelligence behind '
        'automated microdrama promo discovery.'
        '</div>',
        unsafe_allow_html=True
    )

    # ------------------------------------------
    # HERO SECTION
    # ------------------------------------------

    hero_html = """
    <div style="
        background: linear-gradient(120deg, #28204F, #694FD0);
        padding: 35px;
        border-radius: 18px;
        color: white;
        margin-bottom: 25px;
    ">
        <div style="font-size: 42px;">🎬</div>

        <h1 style="color: white; font-size: 32px;">
            PromoGen AI
        </h1>

        <h3 style="color: #D7CDFB;">
            AI-Powered Microdrama Promo Discovery System
        </h3>

        <p style="color: #E2DDFB; font-size: 15px;">
            Transform long-form screenplays into compelling
            20–60 second promotional clip recommendations
            using structured screenplay analysis, rule-based
            scoring and generative AI evaluation.
        </p>
    </div>
    """

    st.html(hero_html)

    # ------------------------------------------
    # CURRENT SYSTEM STATUS
    # ------------------------------------------

    st.markdown("### ⚙️ Current System Status")

    status, status_description = get_evaluation_status()

    if status == "Heuristic Only":
        st.warning(f"**{status}** — {status_description}")

    elif status == "Hybrid Evaluation":
        st.success(f"**{status}** — {status_description}")

    elif status == "Mixed Evaluation":
        st.info(f"**{status}** — {status_description}")

    else:
        st.info(f"**{status}** — {status_description}")

    # ------------------------------------------
    # PROJECT OVERVIEW
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### 🎯 Project Overview")

    st.write("""
    PromoGen AI is designed to identify high-potential
    promotional moments from microdrama screenplays.

    It analyzes structured screenplay events, including dialogue,
    character actions, emotions and camera directions, to identify
    dramatic moments such as betrayals, confrontations, emotional
    revelations and suspenseful sequences.

    The system generates candidate promotional windows and
    evaluates them using a rule-based heuristic scoring approach.

    Gemini-based semantic evaluation is also integrated into
    the project design to assess storytelling quality and help
    rank promising promotional clips when AI evaluation is enabled.
    """)

    # ------------------------------------------
    # KEY FEATURES
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### ✨ Key Features")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### 📄 Screenplay Parsing")

        st.write(
            "Extract episode information, scene boundaries, "
            "dialogue, actions, camera directions and timestamps."
        )

        st.markdown("#### 🔍 Dramatic Event Detection")

        st.write(
            "Identify potentially engaging moments using "
            "emotion labels, event types and dramatic keywords."
        )

        st.markdown("#### 🎞️ Promo Window Generation")

        st.write(
            "Generate candidate promotional segments with "
            "target durations between 20 and 60 seconds."
        )

    with col2:

        st.markdown("#### 📊 Heuristic Scoring")

        st.write(
            "Evaluate candidate windows using event density, "
            "emotional content, dialogue, actions and dramatic keywords."
        )

        st.markdown("#### 🤖 Gemini AI Analysis")

        st.write(
            "Use semantic evaluation to assess hooks, revelations, "
            "emotions, cliffhangers and narrative coherence when enabled."
        )

        st.markdown("#### 🏆 Candidate Ranking")

        st.write(
            "Rank promotional candidates according to their "
            "available evaluation scores."
        )

    # ------------------------------------------
    # TECHNOLOGY STACK
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### 🛠️ Technology Stack")

    technologies = [
        ("🐍", "Python", "Core programming"),
        ("🎨", "Streamlit", "Frontend and dashboard"),
        ("🤖", "Google Gemini", "Semantic AI analysis"),
        ("🐼", "Pandas", "Data processing"),
        ("📦", "JSON", "Structured data storage"),
        ("📊", "Streamlit Charts", "Data visualization")
    ]

    for row in range(0, len(technologies), 3):

        cols = st.columns(3)

        for col, (icon, name, purpose) in zip(
            cols,
            technologies[row:row + 3]
        ):

            card_html = f"""
            <div style="
                background: white;
                padding: 20px;
                border-radius: 13px;
                border: 1px solid #EAE9F2;
                min-height: 125px;
                margin-bottom: 12px;
            ">

                <div style="font-size: 27px;">
                    {icon}
                </div>

                <div style="
                    font-size: 16px;
                    font-weight: 700;
                    color: #282443;
                ">
                    {name}
                </div>

                <div style="
                    font-size: 12px;
                    color: #85849A;
                ">
                    {purpose}
                </div>

            </div>
            """

            with col:
                st.html(card_html)

    # ------------------------------------------
    # SYSTEM WORKFLOW
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### 🔄 System Workflow")

    workflow = [
        (
            "01",
            "Screenplay Input",
            "Upload TXT screenplay files or ZIP archives."
        ),
        (
            "02",
            "Screenplay Parsing",
            "Extract episode metadata, scenes, events and timestamps."
        ),
        (
            "03",
            "Dramatic Event Detection",
            "Identify potentially dramatic events from screenplay content."
        ),
        (
            "04",
            "Candidate Generation",
            "Generate promotional windows from the extracted events."
        ),
        (
            "05",
            "Heuristic Scoring",
            "Calculate rule-based scores for candidate windows."
        ),
        (
            "06",
            "Gemini Evaluation",
            "Perform semantic AI evaluation when Gemini is enabled."
        ),
        (
            "07",
            "Final Ranking",
            "Rank candidates and export the results in JSON and CSV formats."
        )
    ]

    for number, title, description in workflow:

        with st.container(border=True):

            col1, col2 = st.columns([1, 8])

            number_html = f"""
            <div style="
                background: #EDE8FF;
                color: #694FD0;
                border-radius: 10px;
                padding: 10px;
                text-align: center;
                font-weight: 800;
            ">
                {number}
            </div>
            """

            with col1:
                st.html(number_html)

            with col2:
                st.markdown(f"**{title}**")
                st.caption(description)

    # ------------------------------------------
    # SCORING METHODOLOGY
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### 📊 Scoring Methodology")

    st.write("""
    PromoGen AI uses a hybrid scoring design that combines
    rule-based heuristic evaluation with Gemini semantic analysis.

    The heuristic component evaluates measurable screenplay
    characteristics, while the Gemini component evaluates
    narrative and storytelling quality.
    """)

    col1, col2 = st.columns(2)

    with col1:

        st.metric("Heuristic Weight", "30%")
        st.progress(0.30)

        st.caption(
            "Rule-based evaluation of event density, emotional "
            "content, dialogue, actions and dramatic keywords."
        )

    with col2:

        st.metric("Gemini Weight", "70%")
        st.progress(0.70)

        st.caption(
            "Semantic evaluation of hooks, revelations, "
            "emotions, cliffhangers and narrative coherence."
        )

    st.info(
        "Designed Hybrid Formula: Final Score = "
        "(0.30 × Heuristic Score) + (0.70 × Gemini Score). "
        "These prototype-defined weights have not been empirically validated. "
        "When Gemini is disabled, the current pipeline uses the heuristic "
        "score as the final score instead."
    )

    # ------------------------------------------
    # PROJECT OBJECTIVE
    # ------------------------------------------

    st.markdown("---")
    st.markdown("### 🚀 Project Objective")

    st.write("""
    The objective of PromoGen AI is to reduce the manual effort
    involved in identifying promotional moments from lengthy
    microdrama screenplays.

    By combining structured screenplay processing, rule-based
    analysis and AI-based narrative evaluation, the system aims
    to help content teams discover promising short-form
    promotional segments more efficiently.
    """)

    # ------------------------------------------
    # FOOTER
    # ------------------------------------------

    st.markdown("---")

    st.caption(
        "PromoGen AI | AI-Powered Microdrama Promo Discovery System "
        "| Prototype v2.0"
    )
