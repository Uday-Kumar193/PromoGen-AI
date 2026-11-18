
def is_dramatic_event(event):
    """
    Identify dialogue and action events that may contribute
    to an engaging promotional clip.
    """

    event_type = str(event.get("event_type", "")).strip().lower()
    description = str(event.get("description", "")).lower()
    emotion = str(event.get("emotion", "")).lower()

    # Events that can indicate dramatic moments.
    dramatic_keywords = [
        "betray", "betrayal", "confront", "confrontation",
        "argument", "fight", "slap", "cry", "cries",
        "scream", "shout", "reveal", "reveals",
        "secret", "shock", "shocking", "surprise",
        "threat", "death", "murder", "kiss",
        "wedding", "abandon", "insult", "angry",
        "fear", "revenge", "confession", "collapse",
        "rejection", "proposal", "discovery",
        "humiliation", "accuse", "accusation",
        "betrayed", "devastated", "heartbreak",
        "tears", "weeping", "sobbing", "jealous",
        "furious", "furiously", "desperate",
        "begging", "pleading", "forgive",
        "marrying", "marriage", "bride", "groom",
        "wedding altar", "walked through those doors"
    ]

    # General and specific dramatic emotions.
    dramatic_emotions = [
        "anger", "angry", "outraged", "furious",
        "sadness", "sad", "devastated", "heartbroken",
        "fear", "afraid", "terrified", "scared",
        "shock", "shocked", "gasping", "surprised",
        "surprise", "love", "jealousy", "jealous",
        "distress", "distressed", "gloating", "smug",
        "accusing", "accusatory", "choking on tears",
        "crying", "sobbing", "weeping", "desperate",
        "humiliated", "betrayed", "resentful",
        "disbelief", "outraged", "devastation"
    ]

    # Only dialogue and action events are considered.
    if event_type not in ["dialogue", "action"]:
        return False

    # Check the event description.
    if any(keyword in description for keyword in dramatic_keywords):
        return True

    # Check the emotion label.
    if any(emotion_word in emotion for emotion_word in dramatic_emotions):
        return True

    return False


def get_event_time(event, seconds_key, time_key):
    """
    Get event time in seconds.

    First checks the numeric seconds field.
    If unavailable, converts the timestamp string.
    """

    value = event.get(seconds_key)

    if value is not None:
        try:
            return float(value)
        except (ValueError, TypeError):
            pass

    timestamp = event.get(time_key)

    if timestamp is None:
        return 0.0

    try:
        parts = str(timestamp).split(":")

        if len(parts) == 2:
            minutes = float(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds

        return float(timestamp)

    except (ValueError, TypeError):
        return 0.0


def extract_dramatic_events(episode):
    """
    Extract dramatic events from one parsed episode.
    """

    events = episode.get("events", [])

    dramatic_events = [
        event for event in events
        if is_dramatic_event(event)
    ]

    return dramatic_events


def generate_candidate_windows(
    episode,
    window_sizes=(30, 40, 50),
    step_size=10,
    min_dramatic_events=2
):
    """
    Generate possible promotional clip windows.

    A candidate is retained when it contains at least
    the required number of dramatic events.
    """

    events = episode.get("events", [])

    if not events:
        return []

    dramatic_events = extract_dramatic_events(episode)

    if not dramatic_events:
        return []

    # Determine the episode's ending time.
    episode_end = max(
        get_event_time(event, "end_seconds", "end")
        for event in events
    )

    if episode_end <= 0:
        return []

    candidates = []

    # Generate windows of different durations.
    for duration in window_sizes:

        start_time = 0

        while start_time + duration <= episode_end:

            end_time = start_time + duration

            # Find dramatic events overlapping this window.
            events_in_window = []

            for event in dramatic_events:

                event_start = get_event_time(
                    event, "start_seconds", "start"
                )

                event_end = get_event_time(
                    event, "end_seconds", "end"
                )

                overlaps = (
                    event_start < end_time
                    and event_end > start_time
                )

                if overlaps:
                    events_in_window.append(event)

            # Retain windows containing enough dramatic events.
            if len(events_in_window) >= min_dramatic_events:

                candidates.append({
                    "episode_number": episode.get(
                        "episode_number", "Unknown"
                    ),
                    "start_seconds": start_time,
                    "end_seconds": end_time,
                    "duration_seconds": duration,
                    "dramatic_event_count": len(events_in_window),
                    "events": events_in_window
                })

            start_time += step_size

    return candidates


def generate_candidates_for_all_episodes(episodes):
    """
    Generate candidate promotional windows
    for all parsed episodes.
    """

    all_candidates = []

    for episode in episodes:

        episode_candidates = generate_candidate_windows(episode)

        all_candidates.extend(episode_candidates)

    return all_candidates
