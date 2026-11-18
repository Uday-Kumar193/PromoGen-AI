
import re
import json
from pathlib import Path


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FOLDER = BASE_DIR / "data" / "screenplays"

# Save to a separate file initially so your existing
# all_episodes.json is not overwritten before validation.
OUTPUT_FILE = BASE_DIR / "data" / "all_episodes_from_txt.json"


# --------------------------------------------------
# TIMESTAMP CONVERSION
# --------------------------------------------------

def timestamp_to_seconds(timestamp):
    """
    Convert MM:SS.ss into seconds.

    Example:
    02:18.00 -> 138.0
    """

    if not timestamp:
        return 0.0

    minutes, seconds = timestamp.strip().split(":")

    return round(int(minutes) * 60 + float(seconds), 2)


# --------------------------------------------------
# PARSE EPISODE METADATA
# --------------------------------------------------

def extract_metadata(text):

    def get_value(pattern):
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        return match.group(1).strip() if match else ""

    return {
        "episode_number": get_value(
            r"^\s*EPISODE NUMBER:\s*(.+?)\s*$"
        ) or "Unknown",

        "logline": get_value(
            r"^\s*EPISODE LOGLINE:\s*(.+?)\s*$"
        ),

        "continuity_notes": get_value(
            r"^\s*CONTINUITY NOTES:\s*(.+?)\s*$"
        )
    }


# --------------------------------------------------
# PARSE SCENE INFORMATION
# --------------------------------------------------

def extract_scenes(text):

    scenes = []

    scene_pattern = re.compile(
        r"SCENE\s+(\d+)\s*\n"
        r"\s*Scene heading:\s*(.*?)\s*\n"
        r"\s*Scene start:\s*(\d{2}:\d{2}\.\d+)\s*\n"
        r"\s*Scene end:\s*(\d{2}:\d{2}\.\d+)",
        re.IGNORECASE
    )

    for match in scene_pattern.finditer(text):

        scene_number = int(match.group(1))
        heading = match.group(2).strip()
        start = match.group(3)
        end = match.group(4)

        scenes.append({
            "scene_number": scene_number,
            "heading": heading,
            "start": start,
            "end": end,
            "start_seconds": timestamp_to_seconds(start),
            "end_seconds": timestamp_to_seconds(end)
        })

    return scenes


# --------------------------------------------------
# PARSE EVENTS
# --------------------------------------------------

def extract_events(text):

    events = []

    event_pattern = re.compile(
        r"\*\*(.+?):\*\*\s*\n"
        r"\s*Start:\s*\(?(\d{2}:\d{2}\.\d+)\)?\s*\|\s*"
        r"End:\s*\(?(\d{2}:\d{2}\.\d+)\)?\s*\n"
        r"(.*?)"
        r"(?=\n\s*\*\*|\n\s*--- SCRIPT END ---|\Z)",
        re.DOTALL
    )

    for match in event_pattern.finditer(text):

        label_text = match.group(1).strip()
        start = match.group(2)
        end = match.group(3)
        description = match.group(4).strip()

        # Remove surrounding quotation marks.
        description = description.strip().strip('"').strip()

        # Determine event category.
        if label_text.upper() in ["CAMERA", "ACTION", "SOUND FX"]:

            event_type = (
                "sound_fx"
                if label_text.upper() == "SOUND FX"
                else label_text.lower()
            )

            character = None
            emotion = None
            label = label_text.upper()

        else:

            event_type = "dialogue"

            # Example:
            # LADY JULIANA (Confused, Breathless)

            speaker_match = re.match(
                r"^(.*?)\s*\((.*?)\)\s*$",
                label_text
            )

            if speaker_match:

                character = speaker_match.group(1).strip()
                emotion = speaker_match.group(2).strip()

            else:

                character = label_text.strip()
                emotion = None

            label = character

        start_seconds = timestamp_to_seconds(start)
        end_seconds = timestamp_to_seconds(end)

        duration = round(end_seconds - start_seconds, 2)

        events.append({
            "event_type": event_type,
            "label": label,
            "character": character,
            "emotion": emotion,
            "start": start,
            "end": end,
            "start_seconds": start_seconds,
            "end_seconds": end_seconds,
            "duration_seconds": duration,
            "description": description
        })

    return events


# --------------------------------------------------
# PARSE A COMPLETE EPISODE
# --------------------------------------------------

def parse_episode_file(file_path):

    file_path = Path(file_path)

    text = file_path.read_text(
        encoding="utf-8-sig"
    )

    metadata = extract_metadata(text)
    scenes = extract_scenes(text)
    events = extract_events(text)

    return {
        "episode_number": metadata["episode_number"],
        "logline": metadata["logline"],
        "continuity_notes": metadata["continuity_notes"],
        "source_file": file_path.name,
        "scenes": scenes,
        "events": events
    }


# --------------------------------------------------
# PARSE ALL EPISODE FILES
# --------------------------------------------------

def parse_all_episodes(input_folder):

    input_folder = Path(input_folder)

    if not input_folder.exists():
        raise FileNotFoundError(
            f"Input folder does not exist: {input_folder}"
        )

    screenplay_files = sorted(
        input_folder.glob("*.txt")
    )

    if not screenplay_files:
        raise FileNotFoundError(
            f"No TXT screenplay files found in {input_folder}"
        )

    all_episodes = []

    print(f"\nFound {len(screenplay_files)} screenplay files.")
    print("-" * 60)

    for file_path in screenplay_files:

        try:

            episode = parse_episode_file(file_path)

            all_episodes.append(episode)

            print(
                f"Processed {file_path.name}: "
                f"{len(episode['scenes'])} scenes, "
                f"{len(episode['events'])} events"
            )

        except Exception as error:

            print(
                f"Error processing {file_path.name}: {error}"
            )

    return all_episodes


# --------------------------------------------------
# SAVE PARSED EPISODES AS JSON
# --------------------------------------------------

def save_episodes(episodes, output_path):

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open("w", encoding="utf-8") as file:

        json.dump(
            episodes,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nSaved parsed episodes to: {output_path}")


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("PROMOGEN AI - SCREENPLAY PARSER")
    print("=" * 60)

    episodes = parse_all_episodes(INPUT_FOLDER)

    save_episodes(episodes, OUTPUT_FILE)

    total_scenes = sum(
        len(episode["scenes"]) for episode in episodes
    )

    total_events = sum(
        len(episode["events"]) for episode in episodes
    )

    print("\n" + "=" * 60)
    print("PARSING SUMMARY")
    print("=" * 60)

    print(f"Total episodes processed : {len(episodes)}")
    print(f"Total scenes extracted   : {total_scenes}")
    print(f"Total events extracted   : {total_events}")

    print("=" * 60)
    print("PARSING COMPLETED")
    print("=" * 60)
