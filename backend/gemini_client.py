"""
Gemini AI client for intelligent stadium recommendations.
Uses Google's Generative AI SDK to analyze stall data and provide
optimal recommendations based on wait times, crowd density, and match phase.
"""

import json
import re
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig
from backend.config import settings

# ─── Initialization ──────────────────────────────────────────────

_model = None


def get_model():
    """Lazily initialize and return the Gemini model."""
    global _model
    if _model is None:
        vertexai.init(project=settings.GCP_PROJECT_ID, location=settings.GCP_LOCATION)
        _model = GenerativeModel(settings.GEMINI_MODEL)
    return _model


# ─── Prompt Template ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are an intelligent stadium assistant called "Stadium AI". 
Your job is to analyze real-time stadium data and recommend the best stall 
(food counter, restroom, or exit gate) that minimizes total time for the attendee.

Consider these factors:
1. **Wait time**: (queue_length × avg_prep_time) / active_staff
2. **Travel time**: Stalls in the same section as the user are closer (~30 sec), 
   adjacent sections take ~90 sec, and far sections take ~150 sec.
3. **Crowd density**: High density sections have slower movement (+30 sec penalty).
4. **Match phase**: During "timeout", queues will surge soon — factor in predicted growth.
5. **Recommendation balance**: If a stall has been recommended many times recently, 
   slightly penalize it to distribute crowd load.

You MUST respond in valid JSON with exactly these fields:
{
  "recommended_stall": "<stall name>",
  "stall_id": "<stall_id>",
  "estimated_wait_time": <number in seconds>,
  "reasoning": "<clear 2-3 sentence explanation>",
  "time_saved": <number in seconds compared to worst option>
}

Do NOT include any text outside the JSON object. Only output the JSON."""


def _build_user_prompt(
    user_location: str,
    intent: str,
    stalls: list[dict],
    crowd: list[dict],
    event_state: dict,
    recommendation_counts: dict[str, int],
) -> str:
    """Build the user prompt with all context data."""

    # Calculate wait times for each stall
    stall_info = []
    for s in stalls:
        active_staff = s.get("active_staff", 1)
        if active_staff <= 0:
            active_staff = 1
        wait = (s.get("queue_length", 0) * s.get("avg_prep_time", 30)) / active_staff
        rec_count = recommendation_counts.get(s.get("stall_id", ""), 0)
        stall_info.append(
            f"  - {s['name']} (ID: {s['stall_id']}, Type: {s['type']}, "
            f"Location: {s['location']}, Queue: {s['queue_length']}, "
            f"Avg Prep: {s['avg_prep_time']}s, Staff: {s['active_staff']}, "
            f"Wait Time: {wait:.0f}s, Times Recommended Recently: {rec_count})"
        )

    crowd_info = []
    for c in crowd:
        crowd_info.append(f"  - {c['section']}: {c['density']} density")

    return f"""
CURRENT SITUATION:
- User Location: {user_location}
- User Intent: {intent}
- Match Phase: {event_state.get('match_phase', 'mid')}
- Rush Factor: {event_state.get('rush_factor', 5)}/10

AVAILABLE STALLS (filtered for intent: {intent}):
{chr(10).join(stall_info)}

CROWD DENSITY BY SECTION:
{chr(10).join(crowd_info)}

Recommend the best option that minimizes total time (wait + travel). 
Explain your reasoning clearly."""


# ─── Main Function ────────────────────────────────────────────────

def get_ai_recommendation(
    user_location: str,
    intent: str,
    stalls: list[dict],
    crowd: list[dict],
    event_state: dict,
    recommendation_counts: dict[str, int],
) -> dict:
    """
    Get an AI-powered recommendation from Gemini.

    Args:
        user_location: User's current section (e.g., "Section A")
        intent: What the user wants (Food, Restroom, Exit)
        stalls: List of stall data dicts (filtered by intent type)
        crowd: List of crowd density dicts
        event_state: Current match phase and rush factor
        recommendation_counts: How many times each stall was recently recommended

    Returns:
        Dict with recommended_stall, stall_id, estimated_wait_time, reasoning, time_saved
    """
    model = get_model()
    user_prompt = _build_user_prompt(
        user_location, intent, stalls, crowd, event_state, recommendation_counts
    )

    try:
        response = model.generate_content(
            [SYSTEM_PROMPT, user_prompt],
            generation_config=GenerationConfig(
                temperature=0.3,  # Low temperature for consistent recommendations
                max_output_tokens=500,
            ),
        )

        # Parse JSON from response
        text = response.text.strip()

        # Try to extract JSON from the response (handle markdown code blocks)
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
        else:
            result = json.loads(text)

        # Ensure all required fields exist
        required_fields = [
            "recommended_stall", "stall_id", "estimated_wait_time",
            "reasoning", "time_saved",
        ]
        for field in required_fields:
            if field not in result:
                raise ValueError(f"Missing field: {field}")

        return result

    except Exception as e:
        # Fallback: return the stall with lowest calculated wait time
        return _fallback_recommendation(user_location, intent, stalls, crowd, event_state, str(e))


def _fallback_recommendation(
    user_location: str,
    intent: str,
    stalls: list[dict],
    crowd: list[dict],
    event_state: dict,
    error_msg: str,
) -> dict:
    """
    Fallback recommendation when Gemini API fails.
    Uses simple wait-time calculation to pick the best stall.
    """
    if not stalls:
        return {
            "recommended_stall": "N/A",
            "stall_id": "N/A",
            "estimated_wait_time": 0,
            "reasoning": f"No stalls available for intent '{intent}'. (AI error: {error_msg})",
            "time_saved": 0,
        }

    # Calculate wait times and find best/worst
    best_stall = None
    best_wait = float("inf")
    worst_wait = 0

    for s in stalls:
        staff = max(s.get("active_staff", 1), 1)
        wait = (s.get("queue_length", 0) * s.get("avg_prep_time", 30)) / staff

        # Add travel time estimate
        if s.get("location", "") == user_location:
            wait += 30  # Same section
        else:
            wait += 90  # Different section

        if wait < best_wait:
            best_wait = wait
            best_stall = s
        if wait > worst_wait:
            worst_wait = wait

    return {
        "recommended_stall": best_stall["name"],
        "stall_id": best_stall["stall_id"],
        "estimated_wait_time": round(best_wait, 1),
        "reasoning": (
            f"[Fallback mode — AI unavailable: {error_msg}] "
            f"Selected {best_stall['name']} based on lowest calculated wait time "
            f"({best_wait:.0f}s including travel). Queue: {best_stall['queue_length']} people, "
            f"Staff: {best_stall['active_staff']}."
        ),
        "time_saved": round(worst_wait - best_wait, 1),
    }
