
def calculate_heuristic_score(candidate):
    """
    Calculate a rule-based promotional potential score
    for one candidate window.

    Returns a score between 0 and 100.
    """

    events = candidate.get("events", [])

    if not events:
        return 0.0

    # 1. Event density score
    event_count = len(events)

    # More dramatic events generally make a clip more engaging.
    event_density_score = min(event_count / 8, 1.0) * 30

    # 2. Emotional intensity score
    strong_emotions = [
        "anger", "angry", "devastated", "gloating",
        "smug", "outraged", "fear", "shocked",
        "gasping", "crying", "distressed",
        "jealousy", "sadness", "love",
        "choking on tears", "accusing"
    ]

    emotional_events = 0

    for event in events:
        emotion = str(event.get("emotion", "")).lower()

        if any(word in emotion for word in strong_emotions):
            emotional_events += 1

    emotion_ratio = emotional_events / event_count
    emotion_score = emotion_ratio * 30

    # 3. Dialogue and action score
    dialogue_count = sum(
        1 for event in events
        if str(event.get("event_type", "")).lower() == "dialogue"
    )

    action_count = sum(
        1 for event in events
        if str(event.get("event_type", "")).lower() == "action"
    )

    content_ratio = (dialogue_count + action_count) / event_count
    content_score = content_ratio * 20

    # 4. Dramatic keyword score
    dramatic_keywords = [
        "betray", "betrayal", "secret", "reveal",
        "wedding", "abandon", "insult", "revenge",
        "confession", "murder", "death", "kiss",
        "threat", "rejection", "surprise", "shock"
    ]

    keyword_matches = 0

    for event in events:
        description = str(event.get("description", "")).lower()

        if any(word in description for word in dramatic_keywords):
            keyword_matches += 1

    keyword_ratio = keyword_matches / event_count
    keyword_score = keyword_ratio * 20

    # Final heuristic score
    total_score = (
        event_density_score
        + emotion_score
        + content_score
        + keyword_score
    )

    return round(min(total_score, 100), 2)


def score_candidate(candidate):
    """
    Add the heuristic score to one candidate.
    """

    candidate["heuristic_score"] = calculate_heuristic_score(candidate)

    return candidate


def score_all_candidates(candidates):
    """
    Score and rank all candidate windows.
    """

    scored_candidates = [
        score_candidate(candidate)
        for candidate in candidates
    ]

    scored_candidates.sort(
        key=lambda x: x["heuristic_score"],
        reverse=True
    )

    return scored_candidates
