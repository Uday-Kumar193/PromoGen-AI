
from utils.data_loader import load_episodes
from utils.candidate_generator import generate_candidate_windows
from utils.scoring import score_all_candidates
from utils.gemini_analyzer import analyze_candidate

# Step 1: Load Episode 1
episodes = load_episodes()
episode = episodes[0]

# Step 2: Generate candidate windows
candidates = generate_candidate_windows(episode)

# Step 3: Rank candidates using heuristic scoring
scored_candidates = score_all_candidates(candidates)

# Step 4: Select the highest-scoring candidate
best_candidate = scored_candidates[0]

print("\nSelected Candidate")
print("------------------")
print("Episode:", best_candidate["episode_number"])
print("Start:", best_candidate["start_seconds"])
print("End:", best_candidate["end_seconds"])
print("Duration:", best_candidate["duration_seconds"])
print("Heuristic Score:", best_candidate["heuristic_score"])

# Step 5: Evaluate using Gemini
print("\nSending candidate to Gemini AI...")
gemini_result = analyze_candidate(best_candidate)

# Step 6: Display Gemini evaluation
print("\nGEMINI EVALUATION")
print("-----------------")
print("Gemini Score:", gemini_result["gemini_score"])
print("Emotional Impact:", gemini_result["emotional_impact"])
print("Story Clarity:", gemini_result["story_clarity"])
print("Conflict and Suspense:", gemini_result["conflict_suspense"])
print("Opening Hook:", gemini_result["opening_hook"])
print("Ending Impact:", gemini_result["ending_impact"])

print("\nExplanation:")
print(gemini_result["explanation"])

print("\nStrengths:")
for strength in gemini_result["strengths"]:
    print("-", strength)

print("\nWeaknesses:")
for weakness in gemini_result["weaknesses"]:
    print("-", weakness)

print("\nRecommendation:", gemini_result["recommendation"])
