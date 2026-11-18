
import json
import csv
from pathlib import Path

from utils.data_loader import load_episodes
from utils.candidate_generator import generate_candidates_for_all_episodes
from utils.scoring import score_all_candidates
from utils.gemini_analyzer import analyze_candidate
from utils.hybrid_scorer import add_hybrid_score, rank_candidates


# ============================================================
# STEP 1: RUN THE COMPLETE PROMOGEN AI PIPELINE
# ============================================================

def run_pipeline(top_n=5, use_gemini=False):
    """
    Complete PromoGen AI pipeline.

    Steps:
    1. Load episodes
    2. Generate candidate windows
    3. Calculate heuristic scores
    4. Select top candidates
    5. Optionally evaluate using Gemini
    6. Apply heuristic fallback if Gemini fails
    7. Rank final candidates
    8. Return final ranked results
    """

    print("\n" + "=" * 60)
    print("PROMOGEN AI - PROMO DISCOVERY PIPELINE")
    print("=" * 60)

    # --------------------------------------------------------
    # STEP 1: Load episodes
    # --------------------------------------------------------

    print("\nSTEP 1: Loading episodes...")

    episodes = load_episodes()

    if not episodes:
        print("No episodes found. Pipeline stopped.")
        return []

    print(f"Successfully loaded {len(episodes)} episodes.")

    # --------------------------------------------------------
    # STEP 2: Generate candidate windows
    # --------------------------------------------------------

    print("\nSTEP 2: Generate candidate windows...")

    candidates = generate_candidates_for_all_episodes(episodes)

    if not candidates:
        print("No candidate windows generated.")
        return []

    print(f"Generated {len(candidates)} candidate windows.")

    # --------------------------------------------------------
    # STEP 3: Calculate heuristic scores
    # --------------------------------------------------------

    print("\nSTEP 3: Calculating heuristic scores...")

    scored_candidates = score_all_candidates(candidates)

    print("Heuristic scoring completed.")

    # --------------------------------------------------------
    # STEP 4: Select top candidates
    # --------------------------------------------------------

    selected_candidates = scored_candidates[:top_n]

    if not selected_candidates:
        print("No candidates selected.")
        return []

    print(f"\nSelected top {len(selected_candidates)} candidates.")

    # --------------------------------------------------------
    # STEP 5: Evaluate candidates using Gemini or heuristic
    # --------------------------------------------------------

    evaluated_candidates = []

    if use_gemini:

        print("\nSTEP 4: Evaluating candidates using Gemini AI...")

        for index, candidate in enumerate(selected_candidates, start=1):

            print(
                f"\nEvaluating candidate {index}/{len(selected_candidates)}"
            )

            print("Episode:", candidate.get("episode_number"))
            print("Start:", candidate.get("start_seconds"))
            print("End:", candidate.get("end_seconds"))

            try:

                # Send candidate to Gemini for semantic evaluation
                gemini_result = analyze_candidate(candidate)

                if not gemini_result:
                    raise ValueError("Gemini returned an empty result.")

                # Gemini evaluation succeeded.
                # Combine heuristic and Gemini scores using the
                # hybrid scoring function.
                updated_candidate = add_hybrid_score(
                    candidate,
                    gemini_result
                )

                updated_candidate["evaluation_status"] = "Gemini Evaluated"

                print("Gemini Score:", updated_candidate["gemini_score"])
                print("Hybrid Score:", updated_candidate["final_score"])

            except Exception as error:

                # ------------------------------------------------
                # FALLBACK MECHANISM
                # ------------------------------------------------
                # If Gemini fails, retain the candidate and use
                # its heuristic score as the final score.
                # This ensures the pipeline can still produce results.
                # ------------------------------------------------

                print("Gemini evaluation failed:", error)
                print("Using heuristic fallback score.")

                updated_candidate = candidate.copy()

                updated_candidate["gemini_score"] = None

                updated_candidate["final_score"] = candidate.get(
                    "heuristic_score", 0
                )

                updated_candidate["evaluation_status"] = "Heuristic Only"

                updated_candidate["gemini_evaluation"] = None

                print("Fallback Score:", updated_candidate["final_score"])

            evaluated_candidates.append(updated_candidate)

    else:

        # --------------------------------------------------------
        # HEURISTIC-ONLY MODE
        # --------------------------------------------------------
        # Gemini is disabled.
        # No external API calls are made.
        # The heuristic score is used as the final score.
        # --------------------------------------------------------

        print("\nSTEP 4: Gemini disabled.")
        print("Using heuristic scores without API calls.")

        for candidate in selected_candidates:

            updated_candidate = candidate.copy()

            updated_candidate["gemini_score"] = None

            updated_candidate["final_score"] = candidate.get(
                "heuristic_score", 0
            )

            updated_candidate["evaluation_status"] = "Heuristic Only"

            updated_candidate["gemini_evaluation"] = None

            evaluated_candidates.append(updated_candidate)

        print("Heuristic evaluation completed.")

    # --------------------------------------------------------
    # STEP 6: Rank candidates
    # --------------------------------------------------------

    print("\nSTEP 5: Ranking final candidates...")

    final_ranking = rank_candidates(evaluated_candidates)

    if not final_ranking:
        print("No candidates available for ranking.")
        return []

    # --------------------------------------------------------
    # STEP 7: Display final results
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL PROMO CANDIDATE RANKING")
    print("=" * 60)

    for rank, candidate in enumerate(final_ranking, start=1):

        print(f"\nRank: {rank}")

        print("Episode:", candidate.get("episode_number"))

        print("Start:", candidate.get("start_seconds"))

        print("End:", candidate.get("end_seconds"))

        print("Duration:", candidate.get("duration_seconds"))

        print("Heuristic Score:", candidate.get("heuristic_score"))

        print("Gemini Score:", candidate.get("gemini_score"))

        print("Final Score:", candidate.get("final_score"))

        print("Evaluation Status:", candidate.get("evaluation_status"))

    # --------------------------------------------------------
    # STEP 8: Pipeline summary
    # --------------------------------------------------------

    gemini_count = sum(
        1 for candidate in final_ranking
        if candidate.get("evaluation_status") == "Gemini Evaluated"
    )

    fallback_count = sum(
        1 for candidate in final_ranking
        if candidate.get("evaluation_status") == "Heuristic Only"
    )

    print("\n" + "=" * 60)
    print("PIPELINE SUMMARY")
    print("=" * 60)

    print("Total evaluated candidates:", len(final_ranking))

    print("Gemini evaluated:", gemini_count)

    print("Heuristic only:", fallback_count)

    print("\nPipeline completed successfully.")

    # Return final ranked candidates for saving and Streamlit use
    return final_ranking


# ============================================================
# STEP 9: SAVE FINAL RESULTS AS JSON
# ============================================================

def save_results_to_json(results):
    """
    Save the final ranked promo candidates into a JSON file.

    Output:
        data/promogen_pipeline_results.json

    The file stores:
        - Episode information
        - Candidate start and end times
        - Candidate duration
        - Extracted dramatic events
        - Heuristic scores
        - Gemini scores, if available
        - Final scores
        - Evaluation status
    """

    # Locate the project's data folder.
    # This works regardless of the terminal's current directory.
    project_directory = Path(__file__).resolve().parent.parent

    output_directory = project_directory / "data"

    # Create the data directory if it does not already exist.
    output_directory.mkdir(parents=True, exist_ok=True)

    # Define the output JSON filename.
    output_path = output_directory / "promogen_pipeline_results.json"

    # Do not create an empty or misleading results file.
    if not results:
        print("\nNo results available. JSON file was not created.")
        return None

    try:

        # Save all ranked candidate information.
        with open(output_path, "w", encoding="utf-8") as file:

            json.dump(
                results,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\n" + "=" * 60)
        print("RESULTS SAVING")
        print("=" * 60)

        print("JSON file saved successfully.")

        print("File name:", output_path.name)

        print("Location:", output_path)

        print("Total candidates saved:", len(results))

        return output_path

    except (OSError, TypeError, ValueError) as error:

        print("\nError while saving JSON results:", error)

        return None



# ============================================================
# STEP 10: SAVE FINAL RESULTS AS CSV
# ============================================================

def save_results_to_csv(results):
    """
    Save the final ranked promo candidates into a CSV file.

    Output:
        data/promogen_pipeline_ranking.csv

    CSV columns:
        - Rank
        - Episode Number
        - Start Time
        - End Time
        - Duration
        - Heuristic Score
        - Gemini Score
        - Final Score
        - Evaluation Status
        - Number of Dramatic Events
    """

    # Locate the project's data directory.
    project_directory = Path(__file__).resolve().parent.parent

    output_directory = project_directory / "data"

    # Create the data directory if it does not exist.
    output_directory.mkdir(parents=True, exist_ok=True)

    # Define the output CSV filename.
    output_path = output_directory / "promogen_pipeline_ranking.csv"

    # Check whether results are available.
    if not results:
        print("\nNo results available. CSV file was not created.")
        return None

    # Define the CSV column names.
    fieldnames = [
        "Rank",
        "Episode Number",
        "Start Time",
        "End Time",
        "Duration",
        "Heuristic Score",
        "Gemini Score",
        "Final Score",
        "Evaluation Status",
        "Number of Dramatic Events"
    ]

    try:

        # Open the CSV file in write mode.
        with open(
            output_path,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            # Create CSV writer.
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            # Write the column headings.
            writer.writeheader()

            # Write each ranked candidate.
            for rank, candidate in enumerate(results, start=1):

                # Extract candidate information.
                events = candidate.get("events", [])

                row = {
                    "Rank": rank,

                    "Episode Number": candidate.get(
                        "episode_number"
                    ),

                    "Start Time": candidate.get(
                        "start_seconds"
                    ),

                    "End Time": candidate.get(
                        "end_seconds"
                    ),

                    "Duration": candidate.get(
                        "duration_seconds"
                    ),

                    "Heuristic Score": candidate.get(
                        "heuristic_score"
                    ),

                    "Gemini Score": candidate.get(
                        "gemini_score"
                    ),

                    "Final Score": candidate.get(
                        "final_score"
                    ),

                    "Evaluation Status": candidate.get(
                        "evaluation_status"
                    ),

                    "Number of Dramatic Events": len(events)
                }

                writer.writerow(row)

        # Display successful saving information.
        print("\n" + "=" * 60)
        print("CSV RESULTS SAVING")
        print("=" * 60)

        print("CSV file saved successfully.")

        print("File name:", output_path.name)

        print("Location:", output_path)

        print("Total candidates saved:", len(results))

        return output_path

    except (OSError, csv.Error, ValueError) as error:

        print("\nError while saving CSV results:", error)

        return None
# ============================================================
# MAIN EXECUTION
# ============================================================
# ============================================================
# MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    # Pipeline configuration
    TOP_N = 5

    # False = Use heuristic scoring only
    # True = Use Gemini AI with heuristic fallback
    USE_GEMINI = False

    # Run the complete PromoGen AI pipeline
    results = run_pipeline(
        top_n=TOP_N,
        use_gemini=USE_GEMINI
    )

    # Save JSON and CSV files
    if results:

        print("\nSaving pipeline results...")

        # Save complete candidate information in JSON format
        json_file = save_results_to_json(results)

        # Save candidate ranking in CSV format
        csv_file = save_results_to_csv(results)

        if json_file and csv_file:
            print("\nBoth JSON and CSV exports completed successfully.")

    else:

        print("\nNo results generated. Export skipped.")