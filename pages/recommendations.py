
import streamlit as st
import pandas as pd

from utils.data_loader import (
    load_pipeline_results,
    load_pipeline_ranking
)


# ==========================================================
# RECOMMENDATION HELPER FUNCTIONS
# ==========================================================

def get_recommendation_level(score):
    """
    Convert the final score into a recommendation category.

    Prototype display thresholds:
    85 and above: Excellent
    70 to below 85: Strong
    55 to below 70: Moderate
    Below 55: Weak
    """

    if pd.isna(score):
        return "Not Scored"

    if score >= 85:
        return "Excellent"

    elif score >= 70:
        return "Strong"

    elif score >= 55:
        return "Moderate"

    else:
        return "Weak"


def get_recommendation_color(recommendation):
    """
    Return a display color for each recommendation category.
    """

    colors = {
        "Excellent": "#16865B",
        "Strong": "#3976D5",
        "Moderate": "#C58A25",
        "Weak": "#C94B4B",
        "Not Scored": "#777777"
    }

    return colors.get(recommendation, "#777777")


def safe_float(value, default=None):
    """
    Convert a value into a float safely.

    If conversion fails or the value is missing,
    return the specified default value.
    """

    try:
        if pd.isna(value):
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def get_gemini_details(candidate):
    """
    Safely retrieve Gemini evaluation details.

    Gemini evaluation may be None when the pipeline
    runs in heuristic-only mode.

    Supports both direct and nested result structures.
    """

    gemini = candidate.get("gemini_evaluation")

    if not isinstance(gemini, dict):
        return {}

    # Support a nested gemini_result structure.
    if isinstance(gemini.get("gemini_result"), dict):
        return gemini["gemini_result"]

    return gemini


def find_candidate_details(results, episode, start, end):
    """
    Match a candidate in the pipeline JSON using:

    1. Episode number
    2. Start time
    3. End time

    A small tolerance is used for floating-point values.
    """

    if not isinstance(results, list):
        return None

    for item in results:

        if not isinstance(item, dict):
            continue

        item_episode = str(
            item.get("episode_number", "")
        )

        item_start = safe_float(
            item.get("start_seconds"),
            default=-1
        )

        item_end = safe_float(
            item.get("end_seconds"),
            default=-1
        )

        if (
            item_episode == str(episode)
            and abs(item_start - start) < 0.1
            and abs(item_end - end) < 0.1
        ):
            return item

    return None


def format_event_heading(event, index):
    """
    Create a readable heading for a dramatic event.
    """

    event_type = event.get("event_type", "Unknown")
    emotion = event.get("emotion")
    event_start = event.get("start", "")
    event_end = event.get("end", "")

    heading = f"{index}. {str(event_type).title()}"

    if emotion:
        heading += f" | {emotion}"

    if event_start and event_end:
        heading += f" | {event_start} – {event_end}"

    return heading


def get_evaluation_mode(ranking):
    """
    Determine whether the current pipeline results
    use heuristic-only or hybrid evaluation.
    """

    if "Evaluation Status" not in ranking.columns:
        return "Unknown"

    statuses = (
        ranking["Evaluation Status"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    if not statuses:
        return "Unknown"

    if all(status == "Heuristic Only" for status in statuses):
        return "Heuristic Only"

    if all(status == "Gemini Evaluated" for status in statuses):
        return "Hybrid Evaluation"

    return "Mixed Evaluation"


def display_points(points, unavailable_message):
    """
    Display a list of strengths or weaknesses.

    Handles both list and string formats.
    """

    if isinstance(points, list) and points:

        for point in points:
            st.markdown(f"- {point}")

    elif isinstance(points, str) and points.strip():

        st.write(points)

    else:

        st.write(unavailable_message)



def display_uploaded_recommendations():
    """
    Display recommendations generated from the latest screenplay upload.

    Prefer Gemini hybrid results when available.
    Otherwise, display heuristic-only recommendations.
    Does not modify historical or pipeline data.
    """

    # Get uploaded candidates from session state.
    gemini_candidates = st.session_state.get(
        "uploaded_gemini_candidates", []
    )

    heuristic_candidates = st.session_state.get(
        "uploaded_ranked_candidates", []
    )

    gemini_failures = st.session_state.get(
        "uploaded_gemini_failures", []
    )

    # Prefer Gemini-evaluated candidates.
    if gemini_candidates:
        candidates = gemini_candidates
        evaluation_mode = "Hybrid Evaluation"
    elif heuristic_candidates:
        candidates = heuristic_candidates
        evaluation_mode = "Heuristic Only"
    else:
        return False

    st.markdown("## 🎬 Uploaded Screenplay Recommendations")

    if evaluation_mode == "Hybrid Evaluation":
        st.caption(
            "These recommendations use heuristic scoring and "
            "Gemini AI semantic evaluation."
        )
        st.success(
            f"{len(candidates)} Gemini-evaluated candidate(s) available."
        )
    else:
        st.caption(
            "These recommendations were generated using "
            "heuristic scoring."
        )
        st.info(
            "Gemini evaluation has not been completed for this upload."
        )
        st.success(
            f"{len(candidates)} heuristic candidate(s) available."
        )

    # Build ranking table.
    rows = []

    for rank, candidate in enumerate(candidates, start=1):
        start = safe_float(candidate.get("start_seconds"), 0)
        end = safe_float(candidate.get("end_seconds"), 0)

        duration = safe_float(
            candidate.get("duration_seconds", end - start),
            end - start
        )

        heuristic_score = safe_float(
            candidate.get("heuristic_score"), 0
        )

        gemini_score = safe_float(
            candidate.get("gemini_score"), None
        )

        final_score = safe_float(
            candidate.get("final_score"), None
        )

        events = candidate.get("events", [])
        if not isinstance(events, list):
            events = []

        rows.append({
            "Rank": rank,
            "Episode": candidate.get(
                "episode_number",
                candidate.get("episode", "Unknown")
            ),
            "Start Time": f"{int(start // 60):02d}:{int(start % 60):02d}",
            "End Time": f"{int(end // 60):02d}:{int(end % 60):02d}",
            "Duration (s)": round(duration, 2),
            "Events": len(events),
            "Heuristic Score": round(heuristic_score, 2),
            "Gemini Score": (
                round(gemini_score, 2)
                if gemini_score is not None
                else "Not evaluated"
            ),
            "Final Score": (
                round(final_score, 2)
                if final_score is not None
                else round(heuristic_score, 2)
            )
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    # Select a candidate for detailed inspection.
    st.markdown("### 🔍 Inspect a Recommendation")

    selected_index = st.selectbox(
        "Choose a candidate",
        options=list(range(len(candidates))),
        format_func=lambda index: (
            f"Rank {index + 1} | "
            f"{candidates[index].get('episode_number', 'Unknown')} | "
            f"Score: "
            f"{safe_float(candidates[index].get('final_score'), safe_float(candidates[index].get('heuristic_score'), 0)):.2f}"
        ),
        key="uploaded_recommendation_selection"
    )

    selected = candidates[selected_index]

    start = safe_float(selected.get("start_seconds"), 0)
    end = safe_float(selected.get("end_seconds"), 0)

    heuristic_score = safe_float(
        selected.get("heuristic_score"), 0
    )

    gemini_score = safe_float(
        selected.get("gemini_score"), None
    )

    final_score = safe_float(
        selected.get("final_score"), heuristic_score
    )

    # Candidate metrics.
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Start",
        f"{int(start // 60):02d}:{int(start % 60):02d}"
    )

    col2.metric(
        "End",
        f"{int(end // 60):02d}:{int(end % 60):02d}"
    )

    col3.metric(
        "Duration",
        f"{end - start:.2f} seconds"
    )

    st.write(
        "**Episode:**",
        selected.get("episode_number", "Unknown")
    )

    # Scoring breakdown.
    st.markdown("#### 📊 Scoring Breakdown")

    score_cols = st.columns(3)

    score_cols[0].metric(
        "Heuristic Score",
        f"{heuristic_score:.2f}/100"
    )

    score_cols[1].metric(
        "Gemini Score",
        (
            f"{gemini_score:.2f}/100"
            if gemini_score is not None
            else "Not evaluated"
        )
    )

    score_cols[2].metric(
        "Final Score",
        f"{final_score:.2f}/100"
    )

    st.progress(
        min(max(final_score / 100, 0.0), 1.0)
    )

    if evaluation_mode == "Hybrid Evaluation":
        st.success(
            "Hybrid score = 30% Heuristic Score + "
            "70% Gemini Score."
        )

    # Gemini evaluation details.
    gemini = get_gemini_details(selected)

    if gemini:
        st.markdown("#### 🤖 Gemini AI Evaluation")

        explanation = (
            gemini.get("explanation")
            or gemini.get("promo_explanation")
            or "No explanation available."
        )

        st.write(explanation)

        recommendation = gemini.get("recommendation")

        if recommendation:
            st.markdown("**Gemini Recommendation:**")
            st.write(recommendation)

        left, right = st.columns(2)

        with left:
            st.markdown("#### ✅ Strengths")
            display_points(
                gemini.get("strengths", []),
                "No strengths available."
            )

        with right:
            st.markdown("#### ⚠️ Weaknesses")
            display_points(
                gemini.get("weaknesses", []),
                "No weaknesses available."
            )

    else:
        st.info(
            "Gemini evaluation is not available for this candidate. "
            "The displayed score is based on heuristic scoring."
        )

    # Candidate events.
    events = selected.get("events", [])

    if isinstance(events, list) and events:
        st.markdown("#### 🎭 Candidate Events")

        event_rows = []

        for event in events:
            if not isinstance(event, dict):
                continue

            event_rows.append({
                "Type": str(
                    event.get("event_type", "unknown")
                ).upper(),
                "Character": event.get("character") or "-",
                "Emotion": event.get("emotion") or "-",
                "Description": event.get("description") or ""
            })

        if event_rows:
            st.dataframe(
                pd.DataFrame(event_rows),
                use_container_width=True,
                hide_index=True
            )

    # Report Gemini failures, if any.
    if gemini_failures:
        with st.expander("Gemini Evaluation Issues"):
            st.warning(
                f"{len(gemini_failures)} candidate(s) could not "
                "be evaluated successfully by Gemini."
            )

            for failure in gemini_failures:
                st.write(failure)

    return True

# ==========================================================
# MAIN RECOMMENDATIONS PAGE
# ==========================================================

def render_recommendations():
    # Display recommendations generated from uploaded screenplay.
    has_uploaded_results = display_uploaded_recommendations()

    if has_uploaded_results:
        return
    # ------------------------------------------------------
    # PAGE HEADING
    # ------------------------------------------------------

    st.markdown(
        '<div class="main-heading">🎬 Promo Recommendations</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-subtitle">'
        'Explore shortlisted promotional clips and understand '
        'why each moment has been selected.'
        '</div>',
        unsafe_allow_html=True
    )

    # ------------------------------------------------------
    # LOAD NEW PIPELINE DATA
    # ------------------------------------------------------

    try:

        results = load_pipeline_results()
        ranking = load_pipeline_ranking()

    except FileNotFoundError as error:

        st.error(
            f"Required pipeline data file not found: {error}"
        )

        st.info(
            "Run the pipeline first using: "
            "python -m utils.pipeline"
        )

        return

    except Exception as error:

        st.error(
            f"Unable to load recommendation data: {error}"
        )

        return

    # ------------------------------------------------------
    # CHECK DATA AVAILABILITY
    # ------------------------------------------------------

    if not isinstance(results, list) or not results:

        st.warning(
            "No detailed promo candidate results are available."
        )

        return

    if ranking is None or ranking.empty:

        st.warning(
            "The pipeline ranking file is empty."
        )

        return

    # ------------------------------------------------------
    # VALIDATE REQUIRED COLUMNS
    # ------------------------------------------------------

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

        st.info(
            "Please regenerate the pipeline results using "
            "python -m utils.pipeline"
        )

        return

    # ------------------------------------------------------
    # PREPARE RANKING DATA
    # ------------------------------------------------------

    filtered_ranking = ranking.copy()

    # Convert score and time columns into numeric values.
    numeric_columns = [
        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score"
    ]

    for column in numeric_columns:

        filtered_ranking[column] = pd.to_numeric(
            filtered_ranking[column],
            errors="coerce"
        )

    # Remove rows without a valid final score.
    filtered_ranking = filtered_ranking.dropna(
        subset=["Final Score"]
    )

    if filtered_ranking.empty:

        st.warning(
            "No candidates with valid final scores are available."
        )

        return

    # Generate recommendation categories.
    filtered_ranking["Recommendation"] = (
        filtered_ranking["Final Score"].apply(
            get_recommendation_level
        )
    )

    # Sort candidates from highest to lowest score.
    filtered_ranking = filtered_ranking.sort_values(
        by="Final Score",
        ascending=False
    ).reset_index(drop=True)

    # Update ranks after sorting.
    filtered_ranking["Rank"] = range(
        1,
        len(filtered_ranking) + 1
    )

    # ------------------------------------------------------
    # RECOMMENDATION SUMMARY
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown("### 📊 Recommendation Summary")

    summary_col1, summary_col2, summary_col3 = st.columns(3)

    highest_score = filtered_ranking["Final Score"].max()

    average_score = filtered_ranking["Final Score"].mean()

    with summary_col1:

        st.metric(
            "Shortlisted Promos",
            len(filtered_ranking)
        )

    with summary_col2:

        st.metric(
            "Highest Final Score",
            f"{highest_score:.2f}/100"
        )

    with summary_col3:

        st.metric(
            "Average Final Score",
            f"{average_score:.2f}/100"
        )

    # ------------------------------------------------------
    # FILTER RECOMMENDATIONS
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown("### 🔎 Filter Recommendations")

    col1, col2 = st.columns(2)

    with col1:

        recommendation_options = [
            "All",
            "Excellent",
            "Strong",
            "Moderate",
            "Weak"
        ]

        selected_level = st.selectbox(
            "Recommendation Level",
            recommendation_options
        )

    with col2:

        episode_values = (
            filtered_ranking["Episode Number"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        def episode_sort_key(value):
            """
            Sort episode names numerically where possible.
            """

            last_part = value.split()[-1]

            if last_part.isdigit():
                return (0, int(last_part))

            return (1, value)

        episode_options = ["All"] + sorted(
            episode_values,
            key=episode_sort_key
        )

        selected_episode = st.selectbox(
            "Select Episode",
            episode_options
        )

    # Apply recommendation filter.
    if selected_level != "All":

        filtered_ranking = filtered_ranking[
            filtered_ranking["Recommendation"] == selected_level
        ]

    # Apply episode filter.
    if selected_episode != "All":

        filtered_ranking = filtered_ranking[
            filtered_ranking["Episode Number"].astype(str)
            == selected_episode
        ]

    # ------------------------------------------------------
    # CHECK FILTERED RESULTS
    # ------------------------------------------------------

    if filtered_ranking.empty:

        st.info(
            "No candidates match the selected filters. "
            "Please change your filter selection."
        )

        return

    # ------------------------------------------------------
    # FILTERED RESULTS INFORMATION
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown(
        f"### 🎞️ Showing {len(filtered_ranking)} Promo Candidate(s)"
    )

    # Determine evaluation mode for the current results.
    evaluation_mode = get_evaluation_mode(filtered_ranking)

    if evaluation_mode == "Heuristic Only":

        st.info(
            "**Current Evaluation Mode: Heuristic Only**\n\n"
            "These recommendations use rule-based heuristic "
            "scoring. Gemini evaluation was not enabled for "
            "this pipeline run. Therefore, the Final Score "
            "is equal to the Heuristic Score."
        )

    elif evaluation_mode == "Hybrid Evaluation":

        st.info(
            "**Current Evaluation Mode: Hybrid Evaluation**\n\n"
            "These recommendations include heuristic scoring "
            "and Gemini semantic evaluation. The final score "
            "combines the two scores using the configured "
            "prototype weighting."
        )

    elif evaluation_mode == "Mixed Evaluation":

        st.info(
            "**Current Evaluation Mode: Mixed Evaluation**\n\n"
            "The displayed candidates contain a mixture of "
            "evaluation statuses. Check the evaluation status "
            "shown on each candidate card."
        )

    else:

        st.info(
            "The evaluation mode could not be determined "
            "from the pipeline ranking file."
        )

    # ------------------------------------------------------
    # DISPLAY RECOMMENDATION CARDS
    # ------------------------------------------------------

    for _, candidate in filtered_ranking.iterrows():

        # --------------------------------------------------
        # BASIC CANDIDATE INFORMATION
        # --------------------------------------------------

        episode = str(candidate["Episode Number"])

        start = safe_float(
            candidate["Start Time"],
            default=0
        )

        end = safe_float(
            candidate["End Time"],
            default=0
        )

        duration = safe_float(
            candidate["Duration"],
            default=0
        )

        heuristic_score = safe_float(
            candidate["Heuristic Score"],
            default=0
        )

        gemini_score = safe_float(
            candidate["Gemini Score"],
            default=None
        )

        final_score = safe_float(
            candidate["Final Score"],
            default=0
        )

        recommendation = candidate["Recommendation"]

        color = get_recommendation_color(
            recommendation
        )

        # --------------------------------------------------
        # MATCH CSV ROW WITH JSON CANDIDATE DETAILS
        # --------------------------------------------------

        detail = find_candidate_details(
            results,
            episode,
            start,
            end
        )

        if detail is None:

            st.warning(
                f"Detailed candidate data not found for "
                f"{episode}, {start:.1f}s–{end:.1f}s."
            )

            continue

        # Retrieve Gemini evaluation details.
        gemini = get_gemini_details(detail)

        # --------------------------------------------------
        # RECOMMENDATION CARD
        # --------------------------------------------------

        with st.container(border=True):

            # ----------------------------------------------
            # CANDIDATE TITLE AND RECOMMENDATION CATEGORY
            # ----------------------------------------------

            col1, col2 = st.columns([4, 1])

            with col1:

                st.markdown(
                    f"### 🏆 {episode}"
                )

                st.caption(
                    f"Clip: {start:.1f}s – {end:.1f}s "
                    f"| Duration: {duration:.1f}s"
                )

            with col2:

                st.markdown(
                    f"""
                    <div style="
                        background:{color};
                        color:white;
                        padding:8px;
                        text-align:center;
                        border-radius:10px;
                        font-weight:700;">
                        {recommendation}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            # ----------------------------------------------
            # FINAL PROMO SCORE
            # ----------------------------------------------

            st.markdown(
                f"""
                <div style="
                    font-size:32px;
                    font-weight:800;
                    color:{color};">
                    {final_score:.2f}/100
                </div>

                <div style="
                    color:#888;
                    font-size:12px;">
                    Final Promo Score
                </div>
                """,
                unsafe_allow_html=True
            )

            st.progress(
                min(
                    max(final_score / 100, 0.0),
                    1.0
                )
            )

            # ----------------------------------------------
            # SCORING BREAKDOWN
            # ----------------------------------------------

            st.markdown(
                "#### 📊 Scoring Breakdown"
            )

            score_cols = st.columns(3)

            with score_cols[0]:

                st.metric(
                    "Heuristic Score",
                    f"{heuristic_score:.2f}/100"
                )

            with score_cols[1]:

                if gemini_score is not None:

                    st.metric(
                        "Gemini Score",
                        f"{gemini_score:.2f}/100"
                    )

                else:

                    st.metric(
                        "Gemini Score",
                        "Not evaluated"
                    )

            with score_cols[2]:

                st.metric(
                    "Final Score",
                    f"{final_score:.2f}/100"
                )

            # ----------------------------------------------
            # EVALUATION STATUS
            # ----------------------------------------------

            evaluation_status = candidate.get(
                "Evaluation Status",
                "Unknown"
            )

            if pd.isna(evaluation_status):
                evaluation_status = "Unknown"

            st.caption(
                f"Evaluation Status: {evaluation_status}"
            )

            st.markdown("---")

            # ----------------------------------------------
            # GEMINI AI EXPLANATION
            # ----------------------------------------------

            if gemini:

                st.markdown(
                    "#### 🤖 Gemini AI Evaluation"
                )

                explanation = (
                    gemini.get("explanation")
                    or gemini.get("promo_explanation")
                    or "No explanation available."
                )

                st.write(explanation)

                # Gemini recommendation.
                gemini_recommendation = gemini.get(
                    "recommendation"
                )

                if gemini_recommendation:

                    st.markdown(
                        "**Gemini Recommendation:**"
                    )

                    st.write(
                        gemini_recommendation
                    )

                # ------------------------------------------
                # STRENGTHS AND WEAKNESSES
                # ------------------------------------------

                left, right = st.columns(2)

                with left:

                    st.markdown(
                        "#### ✅ Strengths"
                    )

                    strengths = gemini.get(
                        "strengths",
                        []
                    )

                    display_points(
                        strengths,
                        "No strengths available."
                    )

                with right:

                    st.markdown(
                        "#### ⚠️ Weaknesses"
                    )

                    weaknesses = gemini.get(
                        "weaknesses",
                        []
                    )

                    display_points(
                        weaknesses,
                        "No weaknesses available."
                    )

            else:

                st.markdown(
                    "#### 📝 Candidate Analysis"
                )

                st.write(
                    "Gemini evaluation is not available for "
                    "this candidate because the current pipeline "
                    "run used heuristic-only scoring."
                )

            # ----------------------------------------------
            # DRAMATIC EVENTS
            # ----------------------------------------------

            st.markdown("---")

            events = detail.get(
                "events",
                []
            )

            if not isinstance(events, list):
                events = []

            with st.expander(
                f"🎭 View Dramatic Events ({len(events)} events)",
                expanded=False
            ):

                if events:

                    for index, event in enumerate(
                        events,
                        start=1
                    ):

                        if not isinstance(event, dict):
                            continue

                        event_heading = format_event_heading(
                            event,
                            index
                        )

                        description = event.get(
                            "description",
                            "No event description available."
                        )

                        st.markdown(
                            f"**{event_heading}**"
                        )

                        st.write(
                            description
                        )

                else:

                    st.write(
                        "No dramatic event details are available."
                    )

            # ----------------------------------------------
            # CANDIDATE FOOTNOTE
            # ----------------------------------------------

            st.caption(
                "Scores are prototype evaluation scores, "
                "not measured predictions of audience engagement."
            )

    # ------------------------------------------------------
    # PAGE FOOTER
    # ------------------------------------------------------

    st.markdown("---")

    st.caption(
        "PromoGen AI | AI-powered Microdrama Promo Discovery System"
    )
