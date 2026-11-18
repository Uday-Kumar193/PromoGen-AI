
import os
import json
import time

from dotenv import load_dotenv
from google import genai


# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# --------------------------------------------------
# 2. CREATE GEMINI CLIENT
# --------------------------------------------------

def get_gemini_client():
    """Create and return a Gemini API client."""

    if not API_KEY:
        raise ValueError(
            "GEMINI_API_KEY not found. Check your .env file."
        )

    return genai.Client(api_key=API_KEY)


# --------------------------------------------------
# 3. ANALYZE ONE PROMO CANDIDATE
# --------------------------------------------------

def analyze_candidate(candidate):
    """
    Evaluate one promo candidate using Gemini AI.

    Returns:
        Dictionary containing Gemini score,
        explanation, strengths and weaknesses.
    """

    client = get_gemini_client()

    episode = candidate.get("episode_number", "Unknown")
    start = candidate.get("start_seconds", 0)
    end = candidate.get("end_seconds", 0)
    duration = candidate.get("duration_seconds", end - start)

    events = candidate.get("events", [])

    if not events:
        raise ValueError("Candidate contains no screenplay events.")

    # Prepare event information
    event_details = []

    for event in events:
        event_details.append({
            "type": event.get("event_type", ""),
            "character": event.get("character", ""),
            "emotion": event.get("emotion", ""),
            "description": event.get("description", ""),
            "start": event.get("start", ""),
            "end": event.get("end", "")
        })

    # --------------------------------------------------
    # 4. CREATE GEMINI PROMPT
    # --------------------------------------------------

    prompt = f"""
You are an expert microdrama promotional content evaluator.

Evaluate the following screenplay segment for its
potential to become an engaging promotional clip.

CANDIDATE INFORMATION:

Episode: {episode}
Start time: {start} seconds
End time: {end} seconds
Duration: {duration} seconds

SCREENPLAY EVENTS:

{json.dumps(event_details, indent=2)}

Evaluate using these five criteria:

1. Emotional Impact (0-20)
   Does the segment create strong emotions?

2. Story Clarity (0-20)
   Can viewers understand what is happening?

3. Conflict and Suspense (0-20)
   Does the segment contain tension, conflict or mystery?

4. Opening Hook (0-20)
   Does the beginning capture the viewer's attention?

5. Ending Impact (0-20)
   Does the ending create curiosity or encourage viewers
   to watch more?

Return ONLY a valid JSON object:

{{
    "gemini_score": 0,
    "emotional_impact": 0,
    "story_clarity": 0,
    "conflict_suspense": 0,
    "opening_hook": 0,
    "ending_impact": 0,
    "explanation": "Brief explanation",
    "strengths": [
        "Strength 1",
        "Strength 2"
    ],
    "weaknesses": [
        "Weakness 1",
        "Weakness 2"
    ],
    "recommendation": "Excellent"
}}

IMPORTANT:
- Each criterion must be between 0 and 20.
- Total score must equal the sum of all five criteria.
- Base your evaluation only on supplied events.
- Do not invent dialogue or story details.
- Recommendation must be Excellent, Strong, Moderate or Weak.
"""

    # --------------------------------------------------
    # 5. CALL GEMINI WITH AUTOMATIC RETRIES
    # --------------------------------------------------

    response = None
    max_attempts = 4

    for attempt in range(max_attempts):

        try:
            print(
                f"Calling Gemini API "
                f"(Attempt {attempt + 1}/{max_attempts})..."
            )

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            break

        except Exception as error:

            print(f"Gemini API error: {error}")

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    "Gemini evaluation failed after "
                    f"{max_attempts} attempts."
                ) from error

            wait_time = 10 * (attempt + 1)

            print(
                f"Retrying after {wait_time} seconds..."
            )

            time.sleep(wait_time)

    # --------------------------------------------------
    # 6. PARSE GEMINI JSON RESPONSE
    # --------------------------------------------------

    response_text = response.text.strip()

    # Remove Markdown code fences
    if response_text.startswith("```"):
        response_text = response_text.replace("```json", "")
        response_text = response_text.replace("```", "")
        response_text = response_text.strip()

    try:
        result = json.loads(response_text)

    except json.JSONDecodeError as error:
        raise ValueError(
            "Gemini returned an invalid JSON response: "
            + response_text
        ) from error

    # --------------------------------------------------
    # 7. VALIDATE GEMINI SCORES
    # --------------------------------------------------

    criteria = [
        "emotional_impact",
        "story_clarity",
        "conflict_suspense",
        "opening_hook",
        "ending_impact"
    ]

    total_score = 0

    for criterion in criteria:

        score = result.get(criterion)

        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not 0 <= score <= 20
        ):
            raise ValueError(
                f"Invalid Gemini score for {criterion}: {score}"
            )

        total_score += score

    # Calculate total from the five criteria
    result["gemini_score"] = round(total_score, 2)

    # Validate recommendation
    valid_recommendations = [
        "Excellent",
        "Strong",
        "Moderate",
        "Weak"
    ]

    if result.get("recommendation") not in valid_recommendations:
        result["recommendation"] = "Moderate"

    # Add candidate metadata
    result["episode_number"] = episode
    result["start_seconds"] = start
    result["end_seconds"] = end
    result["duration_seconds"] = duration

    return result
