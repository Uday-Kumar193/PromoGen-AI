
from utils.hybrid_scorer import (
    calculate_hybrid_score,
    add_hybrid_score,
    rank_candidates
)

# Test 1: Calculate hybrid score
heuristic_score = 71.25
gemini_score = 80

final_score = calculate_hybrid_score(
    heuristic_score,
    gemini_score
)

print("TEST 1: Hybrid Score")
print("Heuristic Score:", heuristic_score)
print("Gemini Score:", gemini_score)
print("Final Hybrid Score:", final_score)

# Test 2: Add hybrid score to candidate
candidate = {
    "episode_number": "Episode 1",
    "start_seconds": 10,
    "end_seconds": 60,
    "duration_seconds": 50,
    "heuristic_score": 71.25
}

gemini_result = {
    "gemini_score": 80,
    "explanation": "Strong emotional conflict and suspense."
}

updated_candidate = add_hybrid_score(
    candidate,
    gemini_result
)

print("\nTEST 2: Updated Candidate")
print("Final Score:", updated_candidate["final_score"])

# Test 3: Rank multiple candidates
candidates = [
    {"episode_number": "Episode 1", "final_score": 77.38},
    {"episode_number": "Episode 2", "final_score": 85.50},
    {"episode_number": "Episode 3", "final_score": 72.00}
]

ranked = rank_candidates(candidates)

print("\nTEST 3: Candidate Ranking")

for rank, item in enumerate(ranked, start=1):
    print(rank, item["episode_number"], item["final_score"])
