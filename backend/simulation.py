"""
Simulation engine for the AI Stadium Experience Orchestrator.
Dynamically adjusts queue lengths and crowd density based on match phase
to create realistic stadium behavior patterns.
"""

import random
from backend import firebase_client


# ─── Match Phase Effects ─────────────────────────────────────────

# How each match phase affects queue lengths
PHASE_EFFECTS = {
    "start": {"queue_delta_range": (0, 5), "direction": "increase"},
    "mid": {"queue_delta_range": (2, 5), "direction": "decrease"},
    "timeout": {"queue_delta_range": (10, 20), "direction": "increase"},
    "end": {"queue_delta_range": (5, 15), "direction": "increase"},
}

# Rush factor mapping for each phase
PHASE_RUSH_FACTORS = {
    "start": 4,
    "mid": 2,
    "timeout": 9,
    "end": 7,
}


def simulate_queue_update(match_phase: str, stalls: list[dict]) -> list[dict]:
    """
    Simulate queue length changes based on the current match phase.

    During timeouts, queues surge as people rush to concessions.
    During mid-game, queues naturally drain as people watch.

    Args:
        match_phase: Current phase (start, mid, timeout, end)
        stalls: List of stall data dicts

    Returns:
        Updated list of stall dicts with new queue lengths
    """
    effect = PHASE_EFFECTS.get(match_phase, PHASE_EFFECTS["mid"])
    delta_min, delta_max = effect["queue_delta_range"]
    direction = effect["direction"]

    updated_stalls = []
    for stall in stalls:
        delta = random.randint(delta_min, delta_max)

        if direction == "decrease":
            new_queue = max(0, stall["queue_length"] - delta)
        else:
            new_queue = stall["queue_length"] + delta

        # Add some randomness — not all stalls change equally
        noise = random.randint(-2, 2)
        new_queue = max(0, new_queue + noise)

        # Cap queue length at a realistic maximum
        new_queue = min(new_queue, 80)

        stall["queue_length"] = new_queue
        updated_stalls.append(stall)

    return updated_stalls


def calculate_crowd_density(stalls: list[dict]) -> dict[str, str]:
    """
    Calculate crowd density per section based on aggregate queue lengths.

    Sections with higher total queue lengths across their stalls
    are considered to have higher density.

    Returns:
        Dict mapping section name to density level (low/medium/high)
    """
    section_queues: dict[str, int] = {}

    for stall in stalls:
        section = stall.get("location", "Section A")
        section_queues[section] = section_queues.get(section, 0) + stall["queue_length"]

    densities = {}
    for section, total_queue in section_queues.items():
        if total_queue < 20:
            densities[section] = "low"
        elif total_queue < 45:
            densities[section] = "medium"
        else:
            densities[section] = "high"

    return densities


def run_simulation_tick(match_phase: str | None = None) -> dict:
    """
    Run one simulation tick: update queues, recalculate crowd density,
    and persist changes to Firestore.

    Args:
        match_phase: Optional override for match phase. If None, reads from Firestore.

    Returns:
        Dict with updated stalls, crowd densities, and event state.
    """
    # Get current state from Firestore
    stalls = firebase_client.get_all_stalls()
    event_state = firebase_client.get_event_state()

    if not event_state:
        event_state = {"match_phase": "mid", "rush_factor": 5}

    # Use provided match phase or current one
    current_phase = match_phase or event_state.get("match_phase", "mid")

    # Update event state if phase changed
    rush_factor = PHASE_RUSH_FACTORS.get(current_phase, 5)
    firebase_client.update_event_state({
        "match_phase": current_phase,
        "rush_factor": rush_factor,
    })

    # Simulate queue changes
    updated_stalls = simulate_queue_update(current_phase, stalls)

    # Persist updated queue lengths to Firestore
    for stall in updated_stalls:
        firebase_client.update_stall(stall["stall_id"], {
            "queue_length": stall["queue_length"],
        })

    # Recalculate and update crowd density
    densities = calculate_crowd_density(updated_stalls)
    for section, density in densities.items():
        firebase_client.update_crowd(section, {"density": density})

    # Build crowd data for response
    crowd_data = [{"section": s, "density": d} for s, d in densities.items()]

    return {
        "stalls": updated_stalls,
        "crowd": crowd_data,
        "event_state": {
            "match_phase": current_phase,
            "rush_factor": rush_factor,
        },
    }


def apply_manual_overrides(
    queue_overrides: dict[str, int] | None = None,
    crowd_overrides: dict[str, str] | None = None,
    match_phase: str | None = None,
) -> dict:
    """
    Apply manual overrides from the Streamlit UI sliders/dropdowns.
    This allows direct control of simulation parameters.

    Args:
        queue_overrides: { stall_id: new_queue_length }
        crowd_overrides: { section: density }
        match_phase: New match phase

    Returns:
        Dict with updated state after applying overrides.
    """
    # Apply queue overrides
    if queue_overrides:
        for stall_id, new_queue in queue_overrides.items():
            firebase_client.update_stall(stall_id, {"queue_length": max(0, new_queue)})

    # Apply crowd density overrides
    if crowd_overrides:
        for section, density in crowd_overrides.items():
            firebase_client.update_crowd(section, {"density": density})

    # Apply match phase change and run simulation tick
    if match_phase:
        return run_simulation_tick(match_phase)
    elif queue_overrides or crowd_overrides:
        # If only manual overrides, just return current state without simulation
        stalls = firebase_client.get_all_stalls()
        crowd = firebase_client.get_all_crowd()
        event_state = firebase_client.get_event_state() or {
            "match_phase": "mid",
            "rush_factor": 5,
        }
        return {
            "stalls": stalls,
            "crowd": crowd,
            "event_state": event_state,
        }

    # No overrides — run a normal simulation tick
    return run_simulation_tick()
