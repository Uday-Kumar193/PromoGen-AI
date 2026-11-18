
import streamlit as st
import pandas as pd

from utils.data_loader import load_episodes


# ==========================================================
# 1. HELPER FUNCTION: SAFE NUMBER CONVERSION
# ==========================================================

def safe_float(value, default=0.0):
    """
    Convert a value into a floating-point number safely.

    If conversion fails or the value is missing,
    return the default value.
    """

    try:
        if value is None:
            return default

        return float(value)

    except (ValueError, TypeError):
        return default


# ==========================================================
# 2. HELPER FUNCTION: GET EVENT DURATION
# ==========================================================

def get_event_duration(event):
    """
    Get the duration of an event.

    First, use duration_seconds.
    If unavailable, calculate it using start_seconds
    and end_seconds.
    """

    duration = event.get("duration_seconds")

    if duration is not None:
        return max(safe_float(duration), 0.0)

    start = event.get("start_seconds")
    end = event.get("end_seconds")

    if start is not None and end is not None:
        return max(
            safe_float(end) - safe_float(start),
            0.0
        )

    return 0.0


# ==========================================================
# 3. HELPER FUNCTION: GET EVENT TYPE
# ==========================================================

def get_event_type(event):
    """
    Return a normalized event type.
    """

    return str(
        event.get("event_type") or "unknown"
    ).strip().lower()


# ==========================================================
# 4. HELPER FUNCTION: GET SCENE DURATION
# ==========================================================

def get_scene_duration(scene):
    """
    Calculate scene duration using start_seconds
    and end_seconds.

    Use duration_seconds if available.
    """

    duration = scene.get("duration_seconds")

    if duration is not None:
        return max(safe_float(duration), 0.0)

    start = safe_float(scene.get("start_seconds"))
    end = safe_float(scene.get("end_seconds"))

    return max(end - start, 0.0)


# ==========================================================
# 5. HELPER FUNCTION: DISPLAY SCENE EXPLORER
# ==========================================================

def display_scene_explorer(scenes, selected_episode):
    """
    Display extracted scenes of the selected episode.

    The same scene objects are used for:
        1. Scene table
        2. Scene selection dropdown
        3. Individual scene details

    This prevents heading inconsistencies.
    """

    st.markdown("### 🎬 Scene Explorer")

    if not scenes:

        st.info(
            "No scene information is available for this episode."
        )

        return

    # ------------------------------------------------------
    # PREPARE SCENE TABLE DATA
    # ------------------------------------------------------

    scene_rows = []

    for index, scene in enumerate(scenes):

        scene_number = scene.get(
            "scene_number",
            index + 1
        )

        scene_heading = str(
            scene.get("heading") or "Heading not available"
        ).strip()

        scene_rows.append({

            "Scene": scene_number,

            "Scene Heading": scene_heading,

            "Start": scene.get("start", "-"),

            "End": scene.get("end", "-"),

            "Duration (s)": round(
                get_scene_duration(scene),
                2
            )

        })

    scene_df = pd.DataFrame(scene_rows)

    # ------------------------------------------------------
    # SCENE COUNT
    # ------------------------------------------------------

    total_scenes = len(scene_df)

    st.caption(
        f"Total scenes extracted: {total_scenes}"
    )

    # ------------------------------------------------------
    # DYNAMIC TABLE HEIGHT
    # ------------------------------------------------------

    row_height = 36
    header_height = 38

    scene_table_height = min(
        header_height + (total_scenes * row_height) + 5,
        500
    )

    st.dataframe(
        scene_df,
        use_container_width=True,
        hide_index=True,
        height=scene_table_height,
        column_config={

            "Scene": st.column_config.NumberColumn(
                "Scene",
                format="%d",
                width="small"
            ),

            "Scene Heading": st.column_config.TextColumn(
                "Scene Heading",
                width="large"
            ),

            "Start": st.column_config.TextColumn(
                "Start",
                width="small"
            ),

            "End": st.column_config.TextColumn(
                "End",
                width="small"
            ),

            "Duration (s)": st.column_config.NumberColumn(
                "Duration (s)",
                format="%.2f",
                width="small"
            )

        }
    )

    # ------------------------------------------------------
    # INDIVIDUAL SCENE DETAILS
    # ------------------------------------------------------

    st.markdown("#### Inspect Individual Scene")

    scene_options = []

    for index, scene in enumerate(scenes):

        scene_number = scene.get(
            "scene_number",
            index + 1
        )

        scene_heading = str(
            scene.get("heading") or "Heading not available"
        ).strip()

        scene_options.append(
            f"Scene {scene_number} | {scene_heading}"
        )

    selected_scene_index = st.selectbox(
        "Select a scene",
        range(len(scenes)),
        format_func=lambda index: scene_options[index],
        key=f"scene_selector_{selected_episode}"
    )

    selected_scene = scenes[selected_scene_index]

    with st.container(border=True):

        scene_number = selected_scene.get(
            "scene_number",
            selected_scene_index + 1
        )

        scene_heading = str(
            selected_scene.get("heading")
            or "No scene heading available."
        ).strip()

        st.markdown(
            f"**Scene {scene_number}**"
        )

        st.write(scene_heading)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Start Time",
            selected_scene.get("start", "-")
        )

        col2.metric(
            "End Time",
            selected_scene.get("end", "-")
        )

        scene_duration = get_scene_duration(selected_scene)

        col3.metric(
            "Duration",
            f"{scene_duration:.2f} s"
        )


# ==========================================================
# 6. HELPER FUNCTION: DISPLAY EVENT STATISTICS
# ==========================================================

def display_event_statistics(events):
    """
    Calculate and display event statistics for an episode.
    """

    event_types = [
        get_event_type(event)
        for event in events
    ]

    total_events = len(events)

    dialogue_count = event_types.count("dialogue")
    action_count = event_types.count("action")
    camera_count = event_types.count("camera")
    sound_count = event_types.count("sound_fx")
    unknown_count = event_types.count("unknown")

    st.markdown("### 📊 Episode Statistics")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Events", total_events)
    c2.metric("Dialogue", dialogue_count)
    c3.metric("Action", action_count)
    c4.metric("Camera", camera_count)
    c5.metric("Sound FX", sound_count)

    if unknown_count > 0:

        st.caption(
            f"Additional events with unknown type: {unknown_count}"
        )


# ==========================================================
# 7. HELPER FUNCTION: FILTER EVENTS
# ==========================================================

def filter_events(events, event_filter, search_text):
    """
    Filter episode events using event type and search text.

    Search includes:
        - Description
        - Character
        - Label
        - Emotion
    """

    filtered_events = []

    search_query = search_text.strip().lower()

    for event in events:

        event_type = get_event_type(event)

        # Apply event type filter.

        if (
            event_filter != "All"
            and event_type != event_filter
        ):
            continue

        # Prepare searchable information.

        description = str(
            event.get("description") or ""
        )

        label = str(
            event.get("label") or ""
        )

        character = str(
            event.get("character") or ""
        )

        emotion = str(
            event.get("emotion") or ""
        )

        searchable_text = (
            description + " "
            + label + " "
            + character + " "
            + emotion
        ).lower()

        # Apply text search.

        if (
            search_query
            and search_query not in searchable_text
        ):
            continue

        filtered_events.append(event)

    return filtered_events


# ==========================================================
# 8. HELPER FUNCTION: DISPLAY EVENT TABLE
# ==========================================================

def display_event_table(filtered_events):
    """
    Convert filtered events into a DataFrame
    and display them in Streamlit.
    """

    event_rows = []

    for event in filtered_events:

        event_rows.append({

            "Type": get_event_type(event).upper(),

            "Character": event.get("character") or "-",

            "Start": event.get("start", "-"),

            "End": event.get("end", "-"),

            "Duration (s)": round(
                get_event_duration(event),
                2
            ),

            "Description": event.get("description") or ""

        })

    event_df = pd.DataFrame(event_rows)

    st.dataframe(
        event_df,
        use_container_width=True,
        hide_index=True,
        height=400,
        column_config={

            "Type": st.column_config.TextColumn(
                "Event Type",
                width="small"
            ),

            "Character": st.column_config.TextColumn(
                "Character",
                width="medium"
            ),

            "Start": st.column_config.TextColumn(
                "Start Time",
                width="small"
            ),

            "End": st.column_config.TextColumn(
                "End Time",
                width="small"
            ),

            "Duration (s)": st.column_config.NumberColumn(
                "Duration (s)",
                format="%.2f"
            ),

            "Description": st.column_config.TextColumn(
                "Description",
                width="large"
            )

        }
    )


# ==========================================================
# 9. HELPER FUNCTION: DISPLAY INDIVIDUAL EVENT DETAILS
# ==========================================================

def display_event_details(filtered_events, selected_episode):
    """
    Allow users to select and inspect an individual event.
    """

    st.markdown("### 🔍 Event Details")

    event_options = [

        (
            f"{event.get('start', '-')}"
            f" | {get_event_type(event).upper()}"
            f" | {str(event.get('description') or '')[:65]}"
        )

        for event in filtered_events

    ]

    selected_index = st.selectbox(
        "Select an event to inspect",
        range(len(event_options)),
        format_func=lambda index: event_options[index],
        key=f"event_selector_{selected_episode}"
    )

    selected_event = filtered_events[selected_index]

    with st.container(border=True):

        # Event type.

        st.markdown(
            f"#### {get_event_type(selected_event).upper()}"
        )

        # Timestamp information.

        st.write(
            f"**Timestamp:** "
            f"{selected_event.get('start', '-')} – "
            f"{selected_event.get('end', '-')}"
        )

        # Duration.

        duration = get_event_duration(selected_event)

        st.write(
            f"**Duration:** {duration:.2f} seconds"
        )

        # Character information.

        if selected_event.get("character"):

            st.write(
                f"**Character:** {selected_event['character']}"
            )

        # Emotion information.

        if selected_event.get("emotion"):

            st.write(
                f"**Emotion:** {selected_event['emotion']}"
            )

        # Event label.

        if selected_event.get("label"):

            st.write(
                f"**Label:** {selected_event['label']}"
            )

        # Event description.

        st.markdown("**Description**")

        st.write(
            selected_event.get("description")
            or "No description available."
        )


# ==========================================================
# 10. MAIN EPISODE EXPLORER FUNCTION
# ==========================================================

def render_episode_explorer():

    # ------------------------------------------------------
    # PAGE HEADER
    # ------------------------------------------------------

    st.markdown(
        '<div class="main-heading">📚 Episode Explorer</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="main-subtitle">'
        'Explore extracted screenplay content, dialogue, actions '
        'and camera events across all episodes.'
        '</div>',
        unsafe_allow_html=True
    )

    # ------------------------------------------------------
    # LOAD EPISODES
    # PRIORITY: UPLOADED SCREENPLAY
    # FALLBACK: ORIGINAL SAVED DATASET
    # ------------------------------------------------------

    try:

        uploaded_episodes = st.session_state.get(
            "uploaded_episodes",
            []
        )

        if uploaded_episodes:

            episodes = uploaded_episodes

            st.caption(
                "📤 Data source: Latest uploaded screenplay"
            )

        else:

            episodes = load_episodes()

            st.caption(
                "📁 Data source: Original saved dataset"
            )

    except FileNotFoundError as error:

        st.error(
            f"Episode data file not found: {error}"
        )

        return

    except Exception as error:

        st.error(
            f"Unable to load episode data: {error}"
        )

        return

    if not episodes:

        st.warning(
            "No episode data found."
        )

        return

    # ------------------------------------------------------
    # EPISODE SELECTION
    # ------------------------------------------------------

    episode_names = [

        episode.get(
            "episode_number",
            f"Episode {index + 1}"
        )

        for index, episode in enumerate(episodes)

    ]

    selected_episode_index = st.selectbox(
        "Select an episode",
        range(len(episode_names)),
        format_func=lambda index: episode_names[index],
        key="episode_selector"
    )

    episode = episodes[selected_episode_index]

    selected_episode = episode_names[selected_episode_index]

    # ------------------------------------------------------
    # GET EPISODE DATA
    # ------------------------------------------------------

    events = episode.get("events", [])

    scenes = episode.get("scenes", [])

    if not isinstance(events, list):
        events = []

    if not isinstance(scenes, list):
        scenes = []

    # ------------------------------------------------------
    # EPISODE INFORMATION
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown(
        f"## 🎬 {selected_episode}"
    )

    st.markdown("### Episode Logline")

    st.info(
        episode.get("logline")
        or "No logline available."
    )

    st.markdown("### Continuity Notes")

    st.write(
        episode.get("continuity_notes")
        or "No continuity notes available."
    )

    # ------------------------------------------------------
    # EPISODE METADATA
    # ------------------------------------------------------

    st.markdown("### 📁 Episode Information")

    info_col1, info_col2 = st.columns(2)

    with info_col1:

        st.write(
            f"**Scenes Extracted:** {len(scenes)}"
        )

    with info_col2:

        st.write(
            f"**Events Extracted:** {len(events)}"
        )

    # ------------------------------------------------------
    # EPISODE STATISTICS
    # ------------------------------------------------------

    display_event_statistics(events)

    # ------------------------------------------------------
    # SCENE EXPLORER
    # ------------------------------------------------------

    st.markdown("---")

    display_scene_explorer(
        scenes,
        selected_episode
    )

    # ------------------------------------------------------
    # EVENT FILTERS
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown("### 🔎 Search Screenplay Events")

    col1, col2 = st.columns(2)

    with col1:

        event_filter = st.selectbox(
            "Event Type",
            [
                "All",
                "dialogue",
                "action",
                "camera",
                "sound_fx"
            ],
            key="event_type_filter"
        )

    with col2:

        search_text = st.text_input(
            "Search dialogue or description",
            placeholder="e.g. Juliana, betrayal, Gerald...",
            key="event_search"
        )

    # ------------------------------------------------------
    # FILTER EVENT DATA
    # ------------------------------------------------------

    filtered_events = filter_events(
        events,
        event_filter,
        search_text
    )

    st.caption(
        f"Showing {len(filtered_events)} of {len(events)} events"
    )

    # ------------------------------------------------------
    # EVENT TABLE AND DETAILS
    # ------------------------------------------------------

    if filtered_events:

        # Display event table.

        display_event_table(filtered_events)

        # Display individual event details.

        display_event_details(
            filtered_events,
            selected_episode
        )

    else:

        st.info(
            "No events match your selected filters or search text."
        )

    # ------------------------------------------------------
    # SOURCE FILE
    # ------------------------------------------------------

    st.markdown("---")

    st.markdown("### 📄 Source Information")

    st.caption(
        f"Source file: {episode.get('source_file', 'Not available')}"
    )

    st.caption(
        "PromoGen AI | Episode Explorer"
    )
