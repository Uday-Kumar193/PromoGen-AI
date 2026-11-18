
import streamlit as st
import zipfile
import tempfile
import hashlib
import json
import pandas as pd

from pathlib import Path, PurePosixPath
from io import BytesIO
from datetime import datetime

from utils.parser import parse_episode_file
from utils.candidate_generator import generate_candidates_for_all_episodes
from utils.scoring import score_all_candidates
from utils.gemini_analyzer import analyze_candidate
from utils.hybrid_scorer import add_hybrid_score, rank_candidates


# ============================================================
# GENERAL HELPER FUNCTIONS
# ============================================================

def safe_float(value, default=0.0):
    """Safely convert a value to float."""

    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def format_timestamp(seconds):
    """Convert seconds into MM:SS or HH:MM:SS format."""

    try:
        seconds = max(0, int(float(seconds)))
    except (TypeError, ValueError):
        return "-"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    if hours > 0:
        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{remaining_seconds:02d}"
        )

    return f"{minutes:02d}:{remaining_seconds:02d}"


def get_episode_statistics(episodes):
    """Calculate total episodes, scenes, and events."""

    return {
        "episodes": len(episodes),
        "scenes": sum(
            len(episode.get("scenes", []))
            for episode in episodes
        ),
        "events": sum(
            len(episode.get("events", []))
            for episode in episodes
        )
    }


# ============================================================
# SCREENPLAY PARSING
# ============================================================

def parse_single_txt(uploaded_file):
    """Parse one uploaded TXT screenplay file."""

    with tempfile.TemporaryDirectory() as temp_dir:

        temp_path = Path(temp_dir) / Path(uploaded_file.name).name

        temp_path.write_bytes(uploaded_file.getvalue())

        episode = parse_episode_file(temp_path)

        episode["source_file"] = uploaded_file.name

        return episode


def parse_zip_file(uploaded_file):
    """
    Parse TXT screenplay files from a ZIP archive.

    Files are processed individually without extracting
    the complete archive.
    """

    parsed_episodes = []
    failed_files = []

    with zipfile.ZipFile(
        BytesIO(uploaded_file.getvalue())
    ) as archive:

        txt_files = []

        for item in archive.infolist():

            if item.is_dir():
                continue

            archive_path = PurePosixPath(item.filename)

            # Ignore unsafe archive paths.
            if archive_path.is_absolute():
                continue

            if ".." in archive_path.parts:
                continue

            if "__MACOSX" in archive_path.parts:
                continue

            if not archive_path.parts:
                continue

            if ":" in archive_path.parts[0]:
                continue

            if not item.filename.lower().endswith(".txt"):
                continue

            if item.file_size == 0:
                continue

            txt_files.append(item)

        if not txt_files:
            return parsed_episodes, failed_files

        with tempfile.TemporaryDirectory() as temp_dir:

            for index, item in enumerate(txt_files, start=1):

                try:
                    content = archive.read(item)

                    original_name = Path(item.filename).name
                    safe_name = f"{index}_{original_name}"

                    temp_path = Path(temp_dir) / safe_name

                    temp_path.write_bytes(content)

                    episode = parse_episode_file(temp_path)

                    episode["source_file"] = item.filename

                    parsed_episodes.append(episode)

                except Exception as error:

                    failed_files.append({
                        "file": item.filename,
                        "error": str(error)
                    })

    return parsed_episodes, failed_files


def process_uploaded_file(uploaded_file):
    """Parse a TXT or ZIP upload and return parsed episodes."""

    parsed_episodes = []
    failed_files = []

    file_name = uploaded_file.name.lower()

    if file_name.endswith(".txt"):

        try:
            episode = parse_single_txt(uploaded_file)

            parsed_episodes.append(episode)

        except Exception as error:

            raise RuntimeError(
                f"Could not parse screenplay: {error}"
            ) from error

    elif file_name.endswith(".zip"):

        try:
            parsed_episodes, failed_files = parse_zip_file(
                uploaded_file
            )

        except zipfile.BadZipFile as error:

            raise RuntimeError(
                "The uploaded ZIP file is invalid or corrupted."
            ) from error

        except Exception as error:

            raise RuntimeError(
                f"Could not process ZIP file: {error}"
            ) from error

    else:

        raise ValueError(
            "Unsupported file format. Please upload TXT or ZIP."
        )

    return parsed_episodes, failed_files


# ============================================================
# CANDIDATE GENERATION AND HEURISTIC SCORING
# ============================================================

def generate_and_score_candidates(episodes):
    """
    Generate candidate windows from parsed episodes
    and calculate heuristic scores.
    """

    generated_candidates = generate_candidates_for_all_episodes(
        episodes
    )

    # Support either a list or tuple return value.
    if isinstance(generated_candidates, tuple):
        candidates = generated_candidates[0]
    else:
        candidates = generated_candidates

    if candidates is None:
        candidates = []

    if not isinstance(candidates, list):
        raise TypeError(
            "Candidate generator must return a list of candidates."
        )

    if not candidates:
        return [], []

    ranked_candidates = score_all_candidates(candidates)

    return candidates, ranked_candidates


# ============================================================
# GEMINI EVALUATION AND HYBRID SCORING
# ============================================================

def evaluate_candidates_with_gemini(
    ranked_candidates,
    top_n=5,
    progress_callback=None
):
    """
    Evaluate the top heuristic candidates using Gemini.

    Successfully evaluated candidates receive a hybrid score.
    Failed candidates are recorded separately.
    """

    evaluated_candidates = []
    failed_candidates = []

    candidates_to_evaluate = ranked_candidates[:top_n]

    total = len(candidates_to_evaluate)

    for index, candidate in enumerate(
        candidates_to_evaluate,
        start=1
    ):

        try:
            gemini_result = analyze_candidate(candidate)

            if not isinstance(gemini_result, dict):
                raise ValueError(
                    "Gemini returned an invalid evaluation format."
                )

            if "gemini_score" not in gemini_result:
                raise ValueError(
                    "Gemini evaluation did not contain gemini_score."
                )

            gemini_score = safe_float(
                gemini_result.get("gemini_score"),
                -1
            )

            if not 0 <= gemini_score <= 100:
                raise ValueError(
                    "Gemini score must be between 0 and 100. "
                    f"Received: {gemini_score}"
                )

            evaluated_candidate = add_hybrid_score(
                dict(candidate),
                gemini_result
            )

            evaluated_candidates.append(evaluated_candidate)

        except Exception as error:

            failed_candidates.append({
                "rank": index,
                "episode": candidate.get(
                    "episode_number",
                    "Unknown"
                ),
                "error": str(error)
            })

        if progress_callback is not None:
            progress_callback(index, total)

    return (
        rank_candidates(evaluated_candidates),
        failed_candidates
    )


# ============================================================
# CANDIDATE TABLE
# ============================================================

def build_candidate_table(candidates):
    """Convert candidate dictionaries into table rows."""

    rows = []

    for rank, candidate in enumerate(candidates, start=1):

        start_seconds = safe_float(
            candidate.get("start_seconds", candidate.get("start", 0))
        )

        end_seconds = safe_float(
            candidate.get("end_seconds", candidate.get("end", 0))
        )

        duration = safe_float(
            candidate.get(
                "duration_seconds",
                end_seconds - start_seconds
            )
        )

        events = candidate.get("events", [])

        if not isinstance(events, list):
            events = []

        dramatic_event_count = candidate.get(
            "dramatic_event_count",
            candidate.get("num_dramatic_events")
        )

        rows.append({
            "Rank": rank,
            "Episode": candidate.get(
                "episode_number",
                candidate.get("episode", "Unknown")
            ),
            "Start Time": format_timestamp(start_seconds),
            "End Time": format_timestamp(end_seconds),
            "Duration (s)": round(duration, 2),
            "Dramatic Events": (
                dramatic_event_count
                if dramatic_event_count is not None
                else "-"
            ),
            "Events in Window": len(events),
            "Heuristic Score": round(
                safe_float(candidate.get("heuristic_score")),
                2
            )
        })

    return rows


# ============================================================
# DISPLAY CANDIDATE RESULTS
# ============================================================

def display_candidate_results(ranked_candidates):
    """Display, filter, and inspect promotional candidates."""

    st.markdown("---")
    st.markdown("## 🎬 Promotional Candidate Results")

    if not ranked_candidates:

        st.warning(
            "No candidate windows were generated from the uploaded "
            "screenplay. Try uploading an episode with more dramatic events."
        )

        return

    # --------------------------------------------------------
    # OVERALL STATISTICS
    # --------------------------------------------------------

    total_candidates = len(ranked_candidates)

    scores = [
        safe_float(candidate.get("heuristic_score"))
        for candidate in ranked_candidates
    ]

    highest_score = max(scores)
    average_score = sum(scores) / total_candidates

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Candidates Generated",
        f"{total_candidates:,}"
    )

    col2.metric(
        "Highest Heuristic Score",
        f"{highest_score:.2f}"
    )

    col3.metric(
        "Average Heuristic Score",
        f"{average_score:.2f}"
    )

    st.caption(
        "Candidates are ranked using the rule-based heuristic scoring "
        "module. Gemini evaluation is available separately below."
    )

    # --------------------------------------------------------
    # FILTERS
    # --------------------------------------------------------

    st.markdown("### 🔎 Filter Candidates")

    episode_names = sorted({
        str(
            candidate.get(
                "episode_number",
                candidate.get("episode", "Unknown")
            )
        )
        for candidate in ranked_candidates
    })

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        selected_episode = st.selectbox(
            "Filter by episode",
            options=["All Episodes"] + episode_names,
            key="upload_candidate_episode_filter"
        )

    with filter_col2:

        minimum_score = st.slider(
            "Minimum heuristic score",
            min_value=0.0,
            max_value=100.0,
            value=0.0,
            step=5.0,
            key="upload_candidate_score_filter"
        )

    filtered_candidates = []

    for candidate in ranked_candidates:

        candidate_episode = str(
            candidate.get(
                "episode_number",
                candidate.get("episode", "Unknown")
            )
        )

        candidate_score = safe_float(
            candidate.get("heuristic_score")
        )

        episode_matches = (
            selected_episode == "All Episodes"
            or candidate_episode == selected_episode
        )

        score_matches = candidate_score >= minimum_score

        if episode_matches and score_matches:
            filtered_candidates.append(candidate)

    st.caption(
        f"Showing {len(filtered_candidates)} of "
        f"{total_candidates} candidates."
    )

    if not filtered_candidates:

        st.warning(
            "No candidates match the selected filters. "
            "Try lowering the minimum score or selecting All Episodes."
        )

        return

    # --------------------------------------------------------
    # RANKED CANDIDATE TABLE
    # --------------------------------------------------------

    st.markdown("### 🏆 Ranked Candidate Windows")

    candidate_rows = build_candidate_table(filtered_candidates)

    st.dataframe(
        pd.DataFrame(candidate_rows),
        width="stretch",
        hide_index=True,
        height=450
    )

    # --------------------------------------------------------
    # SELECTED CANDIDATE DETAILS
    # --------------------------------------------------------

    st.markdown("### 🔍 Candidate Details")

    selected_index = st.selectbox(
        "Select a candidate to inspect",
        options=list(range(len(filtered_candidates))),
        format_func=lambda index: (
            f"Rank {index + 1} | "
            f"{filtered_candidates[index].get('episode_number', 'Unknown')} | "
            f"Score: "
            f"{safe_float(filtered_candidates[index].get('heuristic_score')):.2f}"
        ),
        key="upload_candidate_detail_selection"
    )

    selected_candidate = filtered_candidates[selected_index]

    start_seconds = safe_float(
        selected_candidate.get("start_seconds", 0)
    )

    end_seconds = safe_float(
        selected_candidate.get("end_seconds", 0)
    )

    duration = safe_float(
        selected_candidate.get(
            "duration_seconds",
            end_seconds - start_seconds
        )
    )

    detail_col1, detail_col2, detail_col3 = st.columns(3)

    detail_col1.metric(
        "Start",
        format_timestamp(start_seconds)
    )

    detail_col2.metric(
        "End",
        format_timestamp(end_seconds)
    )

    detail_col3.metric(
        "Duration",
        f"{duration:.2f} sec"
    )

    st.write(
        "**Episode:**",
        selected_candidate.get("episode_number", "Unknown")
    )

    st.write(
        "**Heuristic Score:**",
        f"{safe_float(selected_candidate.get('heuristic_score')):.2f}/100"
    )

    candidate_events = selected_candidate.get("events", [])

    if candidate_events:

        st.markdown("#### Events in this candidate window")

        event_rows = []

        for event in candidate_events:

            if not isinstance(event, dict):
                continue

            event_rows.append({
                "Type": str(
                    event.get("event_type", "unknown")
                ).upper(),
                "Character": event.get("character") or "-",
                "Emotion": event.get("emotion") or "-",
                "Start": event.get("start", "-"),
                "End": event.get("end", "-"),
                "Description": event.get("description") or ""
            })

        st.dataframe(
            pd.DataFrame(event_rows),
            width="stretch",
            hide_index=True,
            height=300
        )

    else:

        st.info(
            "No event details are available for this candidate."
        )


# ============================================================
# DISPLAY GEMINI EVALUATION RESULTS
# ============================================================

def display_gemini_results(
    evaluated_candidates,
    failed_candidates
):
    """Display Gemini evaluations and final hybrid rankings."""

    st.markdown("---")
    st.markdown("## 🤖 Gemini AI Evaluation Results")

    if evaluated_candidates:

        rows = []

        for rank, candidate in enumerate(
            evaluated_candidates,
            start=1
        ):

            rows.append({
                "Final Rank": rank,
                "Episode": candidate.get(
                    "episode_number",
                    "Unknown"
                ),
                "Start": format_timestamp(
                    candidate.get("start_seconds", 0)
                ),
                "End": format_timestamp(
                    candidate.get("end_seconds", 0)
                ),
                "Heuristic Score": round(
                    safe_float(candidate.get("heuristic_score")),
                    2
                ),
                "Gemini Score": round(
                    safe_float(candidate.get("gemini_score")),
                    2
                ),
                "Hybrid Score": round(
                    safe_float(candidate.get("final_score")),
                    2
                )
            })

        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True
        )

        # ----------------------------------------------------
        # INSPECT AN EVALUATED CANDIDATE
        # ----------------------------------------------------

        selected_index = st.selectbox(
            "Inspect Gemini evaluation",
            options=list(range(len(evaluated_candidates))),
            format_func=lambda index: (
                f"Rank {index + 1} | "
                f"{evaluated_candidates[index].get('episode_number', 'Unknown')} | "
                f"Hybrid: "
                f"{safe_float(evaluated_candidates[index].get('final_score')):.2f}"
            ),
            key="gemini_result_detail_selection"
        )

        selected = evaluated_candidates[selected_index]

        evaluation = selected.get(
            "gemini_evaluation",
            {}
        )

        if not isinstance(evaluation, dict):
            evaluation = {}

        score_col1, score_col2, score_col3 = st.columns(3)

        score_col1.metric(
            "Heuristic",
            f"{safe_float(selected.get('heuristic_score')):.2f}/100"
        )

        score_col2.metric(
            "Gemini",
            f"{safe_float(selected.get('gemini_score')):.2f}/100"
        )

        score_col3.metric(
            "Hybrid",
            f"{safe_float(selected.get('final_score')):.2f}/100"
        )

        # ----------------------------------------------------
        # GEMINI EXPLANATION
        # ----------------------------------------------------

        st.markdown("### Gemini Explanation")

        st.write(
            evaluation.get("explanation")
            or evaluation.get("overall_explanation")
            or "No explanation was returned."
        )

        strengths = evaluation.get("strengths", [])
        weaknesses = evaluation.get("weaknesses", [])

        detail_col1, detail_col2 = st.columns(2)

        with detail_col1:

            st.markdown("**Strengths**")

            if strengths:

                items = (
                    strengths
                    if isinstance(strengths, list)
                    else [strengths]
                )

                for item in items:
                    st.write(f"• {item}")

            else:

                st.write("Not provided.")

        with detail_col2:

            st.markdown("**Weaknesses**")

            if weaknesses:

                items = (
                    weaknesses
                    if isinstance(weaknesses, list)
                    else [weaknesses]
                )

                for item in items:
                    st.write(f"• {item}")

            else:

                st.write("Not provided.")

        recommendation = evaluation.get("recommendation")

        if recommendation:

            st.write(
                "**Gemini Recommendation:**",
                recommendation
            )

    else:

        st.warning(
            "No candidate received a successful Gemini evaluation."
        )

    # --------------------------------------------------------
    # FAILED EVALUATIONS
    # --------------------------------------------------------

    if failed_candidates:

        with st.expander(
            f"View {len(failed_candidates)} Gemini evaluation error(s)"
        ):

            for failure in failed_candidates:

                st.error(
                    f"Candidate {failure['rank']} "
                    f"({failure['episode']}): "
                    f"{failure['error']}"
                )


# ============================================================
# EXPORT HELPERS
# ============================================================

def get_export_recommendation(score):
    """Return a recommendation category based on the final score."""

    if score >= 85:
        return "Excellent"

    if score >= 70:
        return "Strong"

    if score >= 55:
        return "Moderate"

    return "Weak"


def prepare_candidate_export(
    candidate,
    rank,
    evaluation_type
):
    """Prepare a candidate dictionary for export."""

    events = candidate.get("events", [])

    if not isinstance(events, list):
        events = []

    heuristic_score = safe_float(
        candidate.get("heuristic_score"),
        0
    )

    gemini_score = candidate.get("gemini_score")

    if gemini_score is not None:
        gemini_score = safe_float(gemini_score, None)

    final_score = candidate.get("final_score")

    if final_score is not None:

        final_score = safe_float(
            final_score,
            heuristic_score
        )

    elif gemini_score is not None:

        final_score = round(
            0.30 * heuristic_score + 0.70 * gemini_score,
            2
        )

    else:

        final_score = heuristic_score

    start_seconds = safe_float(
        candidate.get("start_seconds", 0)
    )

    end_seconds = safe_float(
        candidate.get("end_seconds", 0)
    )

    duration = safe_float(
        candidate.get(
            "duration_seconds",
            end_seconds - start_seconds
        )
    )

    return {
        "rank": rank,
        "evaluation_type": evaluation_type,
        "episode_number": candidate.get(
            "episode_number",
            candidate.get("episode", "Unknown")
        ),
        "start_seconds": start_seconds,
        "end_seconds": end_seconds,
        "start_timestamp": format_timestamp(start_seconds),
        "end_timestamp": format_timestamp(end_seconds),
        "duration_seconds": duration,
        "heuristic_score": round(heuristic_score, 2),
        "gemini_score": (
            round(gemini_score, 2)
            if gemini_score is not None
            else None
        ),
        "final_score": round(final_score, 2),
        "recommendation": get_export_recommendation(final_score),
        "dramatic_event_count": candidate.get(
            "dramatic_event_count",
            candidate.get("num_dramatic_events")
        ),
        "events": events,
        "gemini_evaluation": candidate.get(
            "gemini_evaluation",
            {}
        )
    }


def build_export_data(
    episodes,
    heuristic_candidates,
    gemini_candidates,
    gemini_failures
):
    """Prepare the latest uploaded screenplay results for export."""

    exported_candidates = []

    # Prefer Gemini hybrid results when available.
    if gemini_candidates:

        for rank, candidate in enumerate(
            gemini_candidates,
            start=1
        ):

            exported_candidates.append(
                prepare_candidate_export(
                    candidate,
                    rank,
                    "Gemini Hybrid"
                )
            )

        evaluation_method = (
            "Hybrid: 30% Heuristic + 70% Gemini"
        )

    else:

        for rank, candidate in enumerate(
            heuristic_candidates,
            start=1
        ):

            exported_candidates.append(
                prepare_candidate_export(
                    candidate,
                    rank,
                    "Heuristic Only"
                )
            )

        evaluation_method = "Heuristic Only"

    statistics = get_episode_statistics(episodes)

    return {
        "project": "PromoGen AI",
        "exported_at": datetime.now().isoformat(
            timespec="seconds"
        ),
        "evaluation_method": evaluation_method,
        "statistics": statistics,
        "total_generated_candidates": len(heuristic_candidates),
        "total_gemini_evaluated": len(gemini_candidates),
        "total_gemini_failures": len(gemini_failures),
        "candidates": exported_candidates,
        "gemini_failures": gemini_failures
    }


def build_csv_export(export_data):
    """Create a CSV containing candidate rankings and AI summaries."""

    rows = []

    for candidate in export_data["candidates"]:

        evaluation = candidate.get(
            "gemini_evaluation",
            {}
        )

        if not isinstance(evaluation, dict):
            evaluation = {}

        events = candidate.get("events", [])

        if not isinstance(events, list):
            events = []

        strengths = evaluation.get("strengths", [])
        weaknesses = evaluation.get("weaknesses", [])

        if isinstance(strengths, list):
            strengths_text = "; ".join(
                str(item) for item in strengths
            )
        else:
            strengths_text = str(strengths or "")

        if isinstance(weaknesses, list):
            weaknesses_text = "; ".join(
                str(item) for item in weaknesses
            )
        else:
            weaknesses_text = str(weaknesses or "")

        rows.append({
            "Rank": candidate["rank"],
            "Evaluation Type": candidate["evaluation_type"],
            "Episode": candidate["episode_number"],
            "Start Time": candidate["start_timestamp"],
            "End Time": candidate["end_timestamp"],
            "Start Seconds": candidate["start_seconds"],
            "End Seconds": candidate["end_seconds"],
            "Duration (seconds)": candidate["duration_seconds"],
            "Heuristic Score": candidate["heuristic_score"],
            "Gemini Score": candidate["gemini_score"],
            "Final Score": candidate["final_score"],
            "Recommendation": candidate["recommendation"],
            "Dramatic Event Count": candidate["dramatic_event_count"],
            "Events in Window": len(events),
            "Event Descriptions": " | ".join(
                str(event.get("description", ""))
                for event in events
                if isinstance(event, dict)
            ),
            "Gemini Explanation": (
                evaluation.get("explanation")
                or evaluation.get("overall_explanation")
                or ""
            ),
            "Gemini Strengths": strengths_text,
            "Gemini Weaknesses": weaknesses_text,
            "Gemini Recommendation": evaluation.get(
                "recommendation",
                ""
            )
        })

    dataframe = pd.DataFrame(rows)

    return dataframe.to_csv(
        index=False
    ).encode("utf-8-sig")


def build_json_export(export_data):
    """Create a JSON export containing complete candidate details."""

    return json.dumps(
        export_data,
        indent=4,
        ensure_ascii=False,
        default=str
    ).encode("utf-8")


def display_export_buttons():
    """Display CSV and JSON download buttons for the latest upload."""

    episodes = st.session_state.get(
        "uploaded_episodes",
        []
    )

    heuristic_candidates = st.session_state.get(
        "uploaded_ranked_candidates",
        []
    )

    gemini_candidates = st.session_state.get(
        "uploaded_gemini_candidates",
        []
    )

    gemini_failures = st.session_state.get(
        "uploaded_gemini_failures",
        []
    )

    if not episodes or not heuristic_candidates:
        return

    export_data = build_export_data(
        episodes,
        heuristic_candidates,
        gemini_candidates,
        gemini_failures
    )

    csv_data = build_csv_export(export_data)
    json_data = build_json_export(export_data)

    st.markdown("---")
    st.markdown("## 📥 Export Recommendations")

    st.write(
        "Download the latest uploaded screenplay results. "
        "CSV contains a candidate summary, while JSON contains "
        "complete event and Gemini evaluation details."
    )

    col1, col2 = st.columns(2)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    with col1:

        st.download_button(
            label="📊 Download CSV",
            data=csv_data,
            file_name=(
                f"promogen_recommendations_{timestamp}.csv"
            ),
            mime="text/csv",
            key="download_uploaded_recommendations_csv",
            width="stretch"
        )

    with col2:

        st.download_button(
            label="📄 Download JSON",
            data=json_data,
            file_name=(
                f"promogen_recommendations_{timestamp}.json"
            ),
            mime="application/json",
            key="download_uploaded_recommendations_json",
            width="stretch"
        )

    st.caption(
        f"Export includes {len(export_data['candidates'])} "
        "ranked candidate(s) from the latest upload."
    )


# ============================================================
# DISPLAY EPISODE DETAILS
# ============================================================

def display_episode_details(episode, index):
    """Display the details of one parsed episode."""

    episode_name = episode.get(
        "episode_number",
        f"Episode {index + 1}"
    )

    scenes = episode.get("scenes", [])
    events = episode.get("events", [])

    with st.expander(
        f"{episode_name} — {len(scenes)} scenes, {len(events)} events"
    ):

        # ----------------------------------------------------
        # BASIC EPISODE INFORMATION
        # ----------------------------------------------------

        st.markdown("### Episode Information")

        st.write(
            "**Logline:**",
            episode.get("logline") or "Not available"
        )

        st.write(
            "**Continuity Notes:**",
            episode.get("continuity_notes") or "Not available"
        )

        st.write(
            "**Source File:**",
            episode.get("source_file") or "Not available"
        )

        col1, col2 = st.columns(2)

        col1.metric("Scenes", len(scenes))
        col2.metric("Events", len(events))

        # ----------------------------------------------------
        # SCENES
        # ----------------------------------------------------

        st.markdown("### Extracted Scenes")

        if scenes:

            scene_rows = []

            for scene in scenes:

                scene_rows.append({
                    "Scene": scene.get("scene_number", "-"),
                    "Heading": scene.get("heading", "-"),
                    "Start": scene.get("start", "-"),
                    "End": scene.get("end", "-"),
                    "Duration (s)": round(
                        safe_float(scene.get("end_seconds"))
                        - safe_float(scene.get("start_seconds")),
                        2
                    )
                })

            st.dataframe(
                pd.DataFrame(scene_rows),
                width="stretch",
                hide_index=True
            )

        else:

            st.info("No scenes were extracted.")

        # ----------------------------------------------------
        # EVENTS
        # ----------------------------------------------------

        st.markdown("### Extracted Events")

        if events:

            event_rows = []

            for event in events:

                event_rows.append({
                    "Type": str(
                        event.get("event_type", "unknown")
                    ).upper(),
                    "Character": event.get("character") or "-",
                    "Emotion": event.get("emotion") or "-",
                    "Start": event.get("start", "-"),
                    "End": event.get("end", "-"),
                    "Description": event.get("description") or ""
                })

            st.dataframe(
                pd.DataFrame(event_rows),
                width="stretch",
                hide_index=True,
                height=350
            )

        else:

            st.info("No events were extracted.")


def display_parsing_results(episodes):
    """Display overall parsing statistics and episode information."""

    statistics = get_episode_statistics(episodes)

    st.success(
        "Screenplay parsing completed successfully!"
    )

    st.markdown("## 📊 Parsing Results")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Episodes Parsed",
        statistics["episodes"]
    )

    col2.metric(
        "Scenes Extracted",
        statistics["scenes"]
    )

    col3.metric(
        "Events Extracted",
        f"{statistics['events']:,}"
    )

    st.markdown("---")
    st.markdown("## 📚 Parsed Episodes")

    for index, episode in enumerate(episodes):
        display_episode_details(episode, index)


# ============================================================
# MAIN UPLOAD PAGE
# ============================================================

def render_upload_screenplay():

    # --------------------------------------------------------
    # PAGE HEADER
    # --------------------------------------------------------

    st.markdown(
        '<div class="main-heading">📤 Upload Screenplay</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-subtitle">'
        'Upload screenplay files to discover powerful '
        'promotional moments.'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")

    # --------------------------------------------------------
    # HERO SECTION
    # --------------------------------------------------------

    st.markdown("""
    <div style="
        background: linear-gradient(120deg, #30205f, #684bd1);
        padding: 30px;
        border-radius: 18px;
        color: white;
    ">
        <h2>Bring Your Story to Life 🎬</h2>
        <p>
            Upload your screenplay to generate and rank
            potential promotional clips.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------------
    # FILE UPLOAD
    # --------------------------------------------------------

    st.markdown("## 📁 Select Your Screenplay Files")

    uploaded_file = st.file_uploader(
        "Choose a screenplay file",
        type=["txt", "zip"],
        help=(
            "Upload one TXT screenplay or a ZIP archive "
            "containing multiple TXT screenplays."
        ),
        key="screenplay_file_uploader"
    )

    # --------------------------------------------------------
    # NO NEW FILE: SHOW PREVIOUS SESSION RESULTS
    # --------------------------------------------------------

    if uploaded_file is None:

        st.info(
            "Upload a TXT file or a ZIP containing TXT screenplays."
        )

        previous_episodes = st.session_state.get(
            "uploaded_episodes",
            []
        )

        previous_candidates = st.session_state.get(
            "uploaded_ranked_candidates",
            []
        )

        previous_gemini_candidates = st.session_state.get(
            "uploaded_gemini_candidates",
            []
        )

        previous_gemini_failures = st.session_state.get(
            "uploaded_gemini_failures",
            []
        )

        if previous_episodes:

            st.markdown("---")
            st.markdown("### Previously Processed Screenplays")

            display_parsing_results(previous_episodes)

            display_candidate_results(previous_candidates)

            if (
                previous_gemini_candidates
                or previous_gemini_failures
            ):

                display_gemini_results(
                    previous_gemini_candidates,
                    previous_gemini_failures
                )

            display_export_buttons()

        return

    # --------------------------------------------------------
    # IDENTIFY UPLOAD
    # --------------------------------------------------------

    file_bytes = uploaded_file.getvalue()

    upload_fingerprint = hashlib.sha256(
        uploaded_file.name.encode("utf-8") + file_bytes
    ).hexdigest()

    previous_fingerprint = st.session_state.get(
        "uploaded_file_fingerprint"
    )

    # --------------------------------------------------------
    # PROCESS ONLY WHEN THE UPLOADED FILE CHANGES
    # --------------------------------------------------------

    if upload_fingerprint != previous_fingerprint:

        with st.spinner(
            "Parsing screenplay and generating promotional candidates..."
        ):

            try:

                parsed_episodes, failed_files = process_uploaded_file(
                    uploaded_file
                )

                if not parsed_episodes:

                    st.session_state["uploaded_episodes"] = []
                    st.session_state["uploaded_candidates"] = []
                    st.session_state["uploaded_ranked_candidates"] = []
                    st.session_state["uploaded_gemini_candidates"] = []
                    st.session_state["uploaded_gemini_failures"] = []
                    st.session_state["uploaded_gemini_attempted"] = False
                    st.session_state["uploaded_failed_files"] = failed_files
                    st.session_state["uploaded_file_fingerprint"] = (
                        upload_fingerprint
                    )

                    st.warning(
                        "No episodes could be parsed from this upload."
                    )

                    for failed in failed_files:

                        st.error(
                            f"{failed['file']}: {failed['error']}"
                        )

                    return

                # Generate candidate windows and calculate scores.
                candidates, ranked_candidates = (
                    generate_and_score_candidates(parsed_episodes)
                )

                # Save results in the current Streamlit session.
                st.session_state["uploaded_episodes"] = parsed_episodes
                st.session_state["uploaded_candidates"] = candidates
                st.session_state["uploaded_ranked_candidates"] = (
                    ranked_candidates
                )

                # Reset Gemini results for a new upload.
                st.session_state["uploaded_gemini_candidates"] = []
                st.session_state["uploaded_gemini_failures"] = []
                st.session_state["uploaded_gemini_attempted"] = False

                st.session_state["uploaded_failed_files"] = failed_files

                st.session_state["uploaded_file_fingerprint"] = (
                    upload_fingerprint
                )

            except Exception as error:

                st.error(
                    "The upload was received, but processing failed."
                )

                st.exception(error)

                return

    # --------------------------------------------------------
    # DISPLAY SAVED SESSION RESULTS
    # --------------------------------------------------------

    parsed_episodes = st.session_state.get(
        "uploaded_episodes",
        []
    )

    ranked_candidates = st.session_state.get(
        "uploaded_ranked_candidates",
        []
    )

    failed_files = st.session_state.get(
        "uploaded_failed_files",
        []
    )

    if not parsed_episodes:

        st.warning(
            "No parsed episode data is available."
        )

        return

    # --------------------------------------------------------
    # PARSING RESULTS
    # --------------------------------------------------------

    display_parsing_results(parsed_episodes)

    # --------------------------------------------------------
    # CANDIDATE GENERATION AND HEURISTIC SCORING
    # --------------------------------------------------------

    display_candidate_results(ranked_candidates)

    # --------------------------------------------------------
    # GEMINI AI EVALUATION
    # --------------------------------------------------------

    st.markdown("---")
    st.markdown("## 🤖 AI-Powered Candidate Evaluation")

    st.write(
        "Evaluate the strongest heuristic candidates with Gemini. "
        "The default is the top five candidates. This step makes API "
        "calls and may take some time depending on model availability."
    )

    gemini_attempted = st.session_state.get(
        "uploaded_gemini_attempted",
        False
    )

    saved_gemini_candidates = st.session_state.get(
        "uploaded_gemini_candidates",
        []
    )

    saved_gemini_failures = st.session_state.get(
        "uploaded_gemini_failures",
        []
    )

    # --------------------------------------------------------
    # RUN GEMINI BUTTON
    # --------------------------------------------------------

    if ranked_candidates and not gemini_attempted:

        if st.button(
            "🚀 Run Gemini Evaluation (Top 5)",
            type="primary",
            key="run_uploaded_gemini_evaluation"
        ):

            progress_bar = st.progress(0)

            status_text = st.empty()

            def update_gemini_progress(current, total):

                progress_bar.progress(
                    current / total if total else 1.0
                )

                status_text.write(
                    f"Evaluating candidate {current} of {total}..."
                )

            try:

                with st.spinner(
                    "Gemini is evaluating promotional candidates..."
                ):

                    evaluated, failures = (
                        evaluate_candidates_with_gemini(
                            ranked_candidates,
                            top_n=5,
                            progress_callback=update_gemini_progress
                        )
                    )

                st.session_state["uploaded_gemini_candidates"] = (
                    evaluated
                )

                st.session_state["uploaded_gemini_failures"] = (
                    failures
                )

                st.session_state["uploaded_gemini_attempted"] = True

                progress_bar.empty()
                status_text.empty()

                if evaluated:

                    st.success(
                        "Gemini evaluation completed for "
                        f"{len(evaluated)} candidate(s)."
                    )

                else:

                    st.warning(
                        "Gemini did not return any successful evaluations. "
                        "Check the errors below and your model/API availability."
                    )

                st.rerun()

            except Exception as error:

                progress_bar.empty()
                status_text.empty()

                st.error(
                    f"Gemini evaluation could not be completed: {error}"
                )

    elif gemini_attempted:

        st.caption(
            "Gemini evaluation has already been attempted for this upload. "
            "It will not run again automatically."
        )

    # --------------------------------------------------------
    # DISPLAY GEMINI RESULTS
    # --------------------------------------------------------

    if saved_gemini_candidates or saved_gemini_failures:

        display_gemini_results(
            saved_gemini_candidates,
            saved_gemini_failures
        )

    # --------------------------------------------------------
    # EXPORT LATEST UPLOAD RESULTS
    # --------------------------------------------------------

    display_export_buttons()

    # --------------------------------------------------------
    # FAILED ZIP FILES
    # --------------------------------------------------------

    if failed_files:

        st.markdown("---")

        st.warning(
            f"{len(failed_files)} file(s) could not be parsed."
        )

        with st.expander("View parsing errors"):

            for failed in failed_files:

                st.error(
                    f"{failed['file']}: {failed['error']}"
                )

    # --------------------------------------------------------
    # PIPELINE STATUS
    # --------------------------------------------------------

    st.markdown("---")

    st.success(
        "Upload processing, candidate generation, and heuristic "
        "scoring are complete."
    )

    st.info(
        "Heuristic scoring is available immediately. Gemini evaluation "
        "can be started manually above. Successful evaluations are "
        "combined using the configured hybrid scoring formula."
    )

    st.caption(
        "PromoGen AI | Screenplay Upload, Candidate Generation, "
        "Heuristic Ranking, Gemini Evaluation and Export"
    )
