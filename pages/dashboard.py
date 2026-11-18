
import streamlit as st
import pandas as pd

from utils.data_loader import (
    load_pipeline_ranking,
    get_project_statistics
)


# ==========================================================
# 1. RECOMMENDATION CATEGORY
# ==========================================================

def get_recommendation_level(score):

    if pd.isna(score):
        return "Not Scored"

    if score >= 85:
        return "Excellent"

    elif score >= 70:
        return "Strong"

    elif score >= 55:
        return "Moderate"

    return "Weak"


# ==========================================================
# 2. FORMAT UPLOADED CANDIDATES
# ==========================================================

def prepare_uploaded_ranking():

    """
    Convert uploaded screenplay candidates into a DataFrame
    compatible with the dashboard.
    
    Gemini hybrid results are preferred when available.
    Otherwise, heuristic results are displayed.
    """

    gemini_candidates = st.session_state.get(
        "uploaded_gemini_candidates",
        []
    )

    heuristic_candidates = st.session_state.get(
        "uploaded_ranked_candidates",
        []
    )

    episodes = st.session_state.get(
        "uploaded_episodes",
        []
    )

    # Prefer Gemini results when available.
    if gemini_candidates:

        candidates = gemini_candidates
        evaluation_mode = "Hybrid Evaluation"

    elif heuristic_candidates:

        candidates = heuristic_candidates
        evaluation_mode = "Heuristic Only"

    else:

        return None, None, None

    rows = []

    for candidate in candidates:

        if not isinstance(candidate, dict):
            continue

        start_time = pd.to_numeric(
            candidate.get("start_seconds", 0),
            errors="coerce"
        )

        end_time = pd.to_numeric(
            candidate.get("end_seconds", 0),
            errors="coerce"
        )

        if pd.isna(start_time):
            start_time = 0.0

        if pd.isna(end_time):
            end_time = 0.0

        duration = pd.to_numeric(
            candidate.get(
                "duration_seconds",
                end_time - start_time
            ),
            errors="coerce"
        )

        if pd.isna(duration):
            duration = end_time - start_time

        heuristic_score = pd.to_numeric(
            candidate.get("heuristic_score"),
            errors="coerce"
        )

        gemini_score = pd.to_numeric(
            candidate.get("gemini_score"),
            errors="coerce"
        )

        final_score = pd.to_numeric(
            candidate.get("final_score"),
            errors="coerce"
        )

        if pd.isna(heuristic_score):
            heuristic_score = 0.0

        # For heuristic-only evaluation, use the heuristic score.
        if evaluation_mode == "Heuristic Only":
            final_score = heuristic_score

        elif pd.isna(final_score):
            if not pd.isna(gemini_score):
                final_score = (
                    0.30 * heuristic_score
                    + 0.70 * gemini_score
                )
            else:
                final_score = heuristic_score

        episode_number = candidate.get(
            "episode_number",
            candidate.get("episode", "Unknown")
        )

        rows.append({

            "Episode Number": episode_number,

            "Start Time": float(start_time),

            "End Time": float(end_time),

            "Duration": float(duration),

            "Heuristic Score": float(heuristic_score),

            "Gemini Score": (
                float(gemini_score)
                if not pd.isna(gemini_score)
                else None
            ),

            "Final Score": float(final_score),

            "Evaluation Status": (
                "Gemini Evaluated"
                if evaluation_mode == "Hybrid Evaluation"
                else "Heuristic Only"
            )

        })

    if not rows:
        return None, None, None

    ranking = pd.DataFrame(rows)

    ranking = ranking.sort_values(
        by="Final Score",
        ascending=False
    ).reset_index(drop=True)

    ranking["Recommendation"] = ranking[
        "Final Score"
    ].apply(get_recommendation_level)

    ranking["Rank"] = range(
        1,
        len(ranking) + 1
    )

    # Calculate statistics from uploaded episodes.
    stats = {

        "total_episodes": len(episodes),

        "total_events": sum(
            len(episode.get("events", []))
            for episode in episodes
        ),

        "total_scenes": sum(
            len(episode.get("scenes", []))
            for episode in episodes
        )

    }

    return ranking, stats, evaluation_mode


# ==========================================================
# 3. EVALUATION MODE
# ==========================================================

def get_evaluation_mode(ranking):

    if "Evaluation Status" not in ranking.columns:
        return "Unknown"

    statuses = (
        ranking["Evaluation Status"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
        .tolist()
    )

    if not statuses:
        return "Unknown"

    if all(status == "Heuristic Only" for status in statuses):
        return "Heuristic Only"

    if all(status == "Gemini Evaluated" for status in statuses):
        return "Hybrid Evaluation"

    return "Mixed or Unknown"


# ==========================================================
# 4. DISPLAY EVALUATION METHODOLOGY
# ==========================================================

def display_evaluation_methodology(ranking, evaluation_mode=None):

    if evaluation_mode is None:
        evaluation_mode = get_evaluation_mode(ranking)

    if evaluation_mode == "Heuristic Only":

        st.info(
            "**Current Evaluation Mode: Heuristic Only**\n\n"
            "Candidates are ranked using rule-based heuristic scoring. "
            "Gemini evaluation has not been completed for this upload. "
            "The displayed Final Score is equal to the Heuristic Score."
        )

    elif evaluation_mode == "Hybrid Evaluation":

        st.info(
            "**Current Evaluation Mode: Hybrid Evaluation**\n\n"
            "Final Score = 30% Rule-Based Heuristic Score + "
            "70% Gemini Semantic Evaluation. These are prototype "
            "scoring weights, not validated predictions of "
            "promotional performance."
        )

    elif evaluation_mode == "Mixed or Unknown":

        st.warning(
            "The evaluation status contains mixed or missing values. "
            "Check individual candidate evaluation results before "
            "interpreting the final scores."
        )

    else:

        st.warning(
            "Evaluation mode could not be determined."
        )


# ==========================================================
# 5. VALIDATE PIPELINE DATA
# ==========================================================

def validate_ranking_data(ranking):

    required_columns = [

        "Episode Number",
        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score"

    ]

    missing_columns = [

        column
        for column in required_columns
        if column not in ranking.columns

    ]

    if missing_columns:

        st.error(
            "The pipeline ranking file is missing required "
            f"columns: {', '.join(missing_columns)}"
        )

        return False

    return True


# ==========================================================
# 6. HERO SECTION
# ==========================================================

def display_hero_section():

    hero_html = """
    <div style="
        background: linear-gradient(120deg, #28204F, #694FD0);
        padding: 30px;
        border-radius: 18px;
        color: white;
        margin-bottom: 28px;
        width: 100%;
        box-sizing: border-box;
    ">

        <div style="
            font-size: 13px;
            letter-spacing: 2px;
            color: #D7CDFB;
            margin-bottom: 10px;
        ">
            AI-POWERED CONTENT DISCOVERY
        </div>

        <h1 style="
            color: white;
            font-size: 30px;
            margin: 0 0 12px 0;
            padding: 0;
        ">
            Turn Screenplays Into Promos ✨
        </h1>

        <p style="
            color: #E2DDFB;
            font-size: 14px;
            margin: 0;
            line-height: 1.6;
        ">
            Discover dramatic moments, emotional hooks and powerful
            cliffhangers with intelligent screenplay analysis.
        </p>

    </div>
    """

    st.html(hero_html)


# ==========================================================
# 7. KPI CARDS
# ==========================================================

def display_kpi_cards(stats, ranking):

    candidates_scored = ranking[
        "Final Score"
    ].notna().sum()

    metrics = [

        {
            "icon": "📚",
            "label": "Episodes Processed",
            "value": f"{stats['total_episodes']:,}"
        },

        {
            "icon": "📝",
            "label": "Events Extracted",
            "value": f"{stats['total_events']:,}"
        },

        {
            "icon": "🎞️",
            "label": "Shortlisted Candidates",
            "value": f"{len(ranking):,}"
        },

        {
            "icon": "📊",
            "label": "Candidates Scored",
            "value": f"{candidates_scored:,}"
        }

    ]

    columns = st.columns(4)

    for column, metric in zip(columns, metrics):

        with column:

            metric_html = f"""
            <div style="
                background: white;
                border: 1px solid #E8E5F0;
                border-radius: 16px;
                padding: 22px 15px;
                min-height: 155px;
                box-shadow: 0 4px 15px rgba(40, 32, 79, 0.05);
                box-sizing: border-box;
            ">

                <div style="
                    font-size: 27px;
                    margin-bottom: 12px;
                ">
                    {metric['icon']}
                </div>

                <div style="
                    color: #77758A;
                    font-size: 13px;
                    line-height: 1.5;
                    min-height: 38px;
                ">
                    {metric['label']}
                </div>

                <div style="
                    color: #28204F;
                    font-size: 28px;
                    font-weight: 700;
                    margin-top: 8px;
                ">
                    {metric['value']}
                </div>

            </div>
            """

            st.html(metric_html)


# ==========================================================
# 8. PREPARE RANKING DATA
# ==========================================================

def prepare_pipeline_ranking(ranking):

    ranking = ranking.copy()

    numeric_columns = [

        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score"

    ]

    for column in numeric_columns:

        ranking[column] = pd.to_numeric(
            ranking[column],
            errors="coerce"
        )

    ranking = ranking.dropna(
        subset=["Final Score"]
    ).copy()

    if ranking.empty:
        return ranking

    ranking["Recommendation"] = ranking[
        "Final Score"
    ].apply(get_recommendation_level)

    ranking = ranking.sort_values(
        by="Final Score",
        ascending=False
    ).reset_index(drop=True)

    ranking["Rank"] = range(
        1,
        len(ranking) + 1
    )

    return ranking


# ==========================================================
# 9. TOP PROMO CANDIDATES
# ==========================================================

def display_top_candidates(ranking):

    st.markdown(
        '<div class="section-heading">'
        '🏆 Top Promo Candidates'
        '</div>',
        unsafe_allow_html=True
    )

    display_columns = [

        "Rank",
        "Episode Number",
        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score",
        "Recommendation"

    ]

    available_columns = [

        column
        for column in display_columns
        if column in ranking.columns

    ]

    display_df = ranking[
        available_columns
    ].head(10).copy()

    numeric_columns = [

        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score"

    ]

    for column in numeric_columns:

        if column in display_df.columns:

            display_df[column] = display_df[
                column
            ].round(2)

    display_df = display_df.rename(
        columns={

            "Episode Number": "Episode",

            "Start Time": "Start (s)",

            "End Time": "End (s)",

            "Heuristic Score": "Heuristic",

            "Gemini Score": "Gemini"

        }
    )

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        height=350
    )


# ==========================================================
# 10. ANALYTICS OVERVIEW
# ==========================================================

def display_analytics(ranking):

    st.markdown(
        '<div class="section-heading">'
        '📊 Analytics Overview'
        '</div>',
        unsafe_allow_html=True
    )

    left, right = st.columns(2)

    # ------------------------------------------------------
    # FINAL SCORE COMPARISON
    # ------------------------------------------------------

    with left:

        st.markdown("#### Final Score Comparison")

        chart_df = ranking.copy()

        chart_df["Candidate"] = (

            "Rank "
            + chart_df["Rank"].astype(str)

            + " | "

            + chart_df["Episode Number"].astype(str)

            + " | "

            + chart_df["Start Time"].round(1).astype(str)

            + "s–"

            + chart_df["End Time"].round(1).astype(str)

            + "s"

        )

        score_chart = chart_df.set_index(
            "Candidate"
        )[["Final Score"]].head(10)

        st.bar_chart(
            score_chart,
            color="#7959D9"
        )

    # ------------------------------------------------------
    # RECOMMENDATION DISTRIBUTION
    # ------------------------------------------------------

    with right:

        st.markdown("#### Recommendation Distribution")

        recommendation_counts = (
            ranking["Recommendation"]
            .value_counts()
            .reindex(
                [
                    "Excellent",
                    "Strong",
                    "Moderate",
                    "Weak"
                ],
                fill_value=0
            )
        )

        distribution_df = pd.DataFrame({

            "Candidates": recommendation_counts

        })

        st.bar_chart(
            distribution_df,
            color="#9275E5"
        )


# ==========================================================
# 11. SCORE SUMMARY
# ==========================================================

def display_score_summary(ranking):

    st.markdown(
        '<div class="section-heading">'
        '⭐ Score Summary'
        '</div>',
        unsafe_allow_html=True
    )

    valid_scores = ranking[
        "Final Score"
    ].dropna()

    if valid_scores.empty:

        highest_score = 0.0
        average_score = 0.0

    else:

        highest_score = valid_scores.max()
        average_score = valid_scores.mean()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Highest Score",
        f"{highest_score:.2f}/100"
    )

    col2.metric(
        "Average Score",
        f"{average_score:.2f}/100"
    )

    col3.metric(
        "Shortlisted Candidates",
        len(ranking)
    )


# ==========================================================
# 12. MAIN DASHBOARD FUNCTION
# ==========================================================

def render_dashboard():

    # ------------------------------------------------------
    # PAGE HEADER
    # ------------------------------------------------------

    st.markdown(
        '<div class="main-heading">Dashboard Overview</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-subtitle">'
        'Discover powerful promotional moments from microdrama '
        'screenplays using intelligent screenplay analysis.'
        '</div>',
        unsafe_allow_html=True
    )

    # ------------------------------------------------------
    # HERO SECTION
    # ------------------------------------------------------

    display_hero_section()

    # ------------------------------------------------------
    # CHECK FOR UPLOADED SCREENPLAY RESULTS
    # ------------------------------------------------------

    uploaded_episodes = st.session_state.get(
        "uploaded_episodes",
        []
    )

    uploaded_ranking, uploaded_stats, uploaded_mode = (
        prepare_uploaded_ranking()
    )

    # ------------------------------------------------------
    # SELECT DATA SOURCE
    # ------------------------------------------------------

    if uploaded_episodes and uploaded_ranking is not None:

        ranking = uploaded_ranking
        stats = uploaded_stats
        evaluation_mode = uploaded_mode

        st.success(
            "Dashboard is displaying results from your latest "
            "uploaded screenplay."
        )

        data_source = "Uploaded Screenplay"

    else:

        try:

            stats = get_project_statistics()

            ranking = load_pipeline_ranking()

        except FileNotFoundError as error:

            st.error(
                f"Required project data file not found: {error}"
            )

            st.info(
                "Upload a screenplay from the Upload Screenplay page "
                "or generate pipeline results using "
                "python -m utils.pipeline."
            )

            return

        except Exception as error:

            st.error(
                f"Unable to load dashboard data: {error}"
            )

            return

        if ranking is None or ranking.empty:

            st.warning(
                "No pipeline ranking data is available."
            )

            st.info(
                "Upload a screenplay or generate pipeline results."
            )

            return

        if not validate_ranking_data(ranking):
            return

        ranking = prepare_pipeline_ranking(ranking)

        if ranking.empty:

            st.warning(
                "No candidates with valid final scores are available."
            )

            return

        evaluation_mode = get_evaluation_mode(ranking)

        data_source = "Saved Pipeline Results"

        st.info(
            "No uploaded screenplay results are available. "
            "Displaying the saved pipeline results instead."
        )

    # ------------------------------------------------------
    # DATA SOURCE INFORMATION
    # ------------------------------------------------------

    st.caption(
        f"Data source: {data_source}"
    )

    # ------------------------------------------------------
    # KPI METRICS
    # ------------------------------------------------------

    display_kpi_cards(
        stats,
        ranking
    )

    # ------------------------------------------------------
    # TOP CANDIDATES
    # ------------------------------------------------------

    display_top_candidates(ranking)

    # ------------------------------------------------------
    # ANALYTICS
    # ------------------------------------------------------

    display_analytics(ranking)

    # ------------------------------------------------------
    # SCORE SUMMARY
    # ------------------------------------------------------

    display_score_summary(ranking)

    # ------------------------------------------------------
    # EVALUATION METHODOLOGY
    # ------------------------------------------------------

    st.markdown("---")

    display_evaluation_methodology(
        ranking,
        evaluation_mode
    )

    # ------------------------------------------------------
    # FOOTER
    # ------------------------------------------------------

    st.caption(
        "PromoGen AI | AI-powered Microdrama Promo Discovery System"
    )
