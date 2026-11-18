
from utils.data_loader import (
    load_episodes,
    load_results,
    load_ranking,
    load_pipeline_results,
    load_pipeline_ranking,
    get_project_statistics
)


print("\n========== DATA LOADER TEST ==========")

# Test 1: Load episodes
episodes = load_episodes()
print("\nEpisodes loaded:", len(episodes))

# Test 2: Load historical Gemini results
historical_results = load_results()
print("Historical Gemini results:", len(historical_results))

# Test 3: Load historical ranking
historical_ranking = load_ranking()
print("Historical ranking rows:", len(historical_ranking))

# Test 4: Load new pipeline JSON
pipeline_results = load_pipeline_results()
print("New pipeline JSON candidates:", len(pipeline_results))

# Test 5: Load new pipeline CSV
pipeline_ranking = load_pipeline_ranking()
print("New pipeline CSV rows:", len(pipeline_ranking))

# Test 6: Project statistics
statistics = get_project_statistics()

print("\nPROJECT STATISTICS")

for key, value in statistics.items():
    print(f"{key}: {value}")

print("\nAll data loader tests completed.")
