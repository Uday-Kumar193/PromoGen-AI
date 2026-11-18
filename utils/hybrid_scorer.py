
def calculate_hybrid_score(heuristic_score, gemini_score):
    """
    Combine heuristic and Gemini scores.

    Heuristic contribution: 30%
    Gemini contribution: 70%
    """

    if not 0 <= heuristic_score <= 100:
        raise ValueError("Heuristic score must be between 0 and 100.")

    if not 0 <= gemini_score <= 100:
        raise ValueError("Gemini score must be between 0 and 100.")

    final_score = (
        0.30 * heuristic_score
        + 0.70 * gemini_score
    )

    return round(final_score, 2)


def add_hybrid_score(candidate, gemini_result):
    """
    Add Gemini and hybrid scores to a candidate.
    """

    heuristic_score = candidate.get("heuristic_score", 0)
    gemini_score = gemini_result.get("gemini_score", 0)

    final_score = calculate_hybrid_score(
        heuristic_score,
        gemini_score
    )

    candidate["gemini_score"] = gemini_score
    candidate["final_score"] = final_score

    candidate["gemini_evaluation"] = gemini_result

    return candidate


def rank_candidates(candidates):
    """
    Rank candidates by final hybrid score.
    """

    return sorted(
        candidates,
        key=lambda candidate: candidate.get("final_score", 0),
        reverse=True
    )
