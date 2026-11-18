
from utils.data_loader import load_episodes
from utils.candidate_generator import generate_candidate_windows
from utils.scoring import score_all_candidates

# Load episodes
episodes = load_episodes()
episode = episodes[0]

# Generate candidate windows
candidates = generate_candidate_windows(episode)

# Calculate heuristic scores
scored = score_all_candidates(candidates)

print("Episode:", episode["episode_number"])
print("Total candidates:", len(scored))

print("\nTOP 5 CANDIDATES:")

for candidate in scored[:5]:
    print(
        "Start:", candidate["start_seconds"],
        "| End:", candidate["end_seconds"],
        "| Duration:", candidate["duration_seconds"],
        "| Dramatic Events:", candidate["dramatic_event_count"],
        "| Heuristic Score:", candidate["heuristic_score"]
    )
