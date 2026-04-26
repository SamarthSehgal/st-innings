"""
AI Stadium Experience Orchestrator — FastAPI Backend

Main application entry point with all API endpoints:
  - POST /get-suggestion  → AI-powered stall recommendation
  - GET  /live-data       → Real-time stall + crowd data
  - POST /simulate-update → Update simulation parameters
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from collections import defaultdict

from backend.models import (
    SuggestionRequest,
    SuggestionResponse,
    SimulationUpdate,
    LiveDataResponse,
    StallData,
    CrowdData,
    EventState,
)
from backend import firebase_client
from backend import gemini_client
from backend import simulation

# ─── App Setup ────────────────────────────────────────────────────

app = FastAPI(
    title="AI Stadium Experience Orchestrator",
    description="Intelligent crowd management and stall recommendation system for sporting venues.",
    version="1.0.0",
)

@app.get("/")
def home():
    return {"message": "Backend working"}

# Allow CORS for Streamlit frontend (runs on different port)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── In-Memory State ─────────────────────────────────────────────

# Track recommendation counts per stall to avoid overloading any single stall.
# Resets periodically or can be reset manually.
recommendation_counts: dict[str, int] = defaultdict(int)


# ─── Intent to Stall Type Mapping ────────────────────────────────

INTENT_TYPE_MAP = {
    "Food": "food",
    "Restroom": "restroom",
    "Exit": "exit",
}


# ─── Endpoints ────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "AI Stadium Experience Orchestrator",
        "version": "1.0.0",
    }


@app.post("/get-suggestion", response_model=SuggestionResponse, tags=["AI"])
async def get_suggestion(request: SuggestionRequest):
    """
    Get an AI-powered stall recommendation based on user location,
    intent, current queue data, crowd density, and match phase.
    """
    try:
        # Map intent to stall type
        stall_type = INTENT_TYPE_MAP.get(request.intent)
        if not stall_type:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid intent: {request.intent}. Must be one of: Food, Restroom, Exit",
            )

        # Fetch data from Firestore
        all_stalls = firebase_client.get_all_stalls()
        crowd = firebase_client.get_all_crowd()
        event_state = firebase_client.get_event_state()

        if not event_state:
            event_state = {"match_phase": "mid", "rush_factor": 5}

        # Filter stalls by intent type
        filtered_stalls = [s for s in all_stalls if s.get("type") == stall_type]

        if not filtered_stalls:
            raise HTTPException(
                status_code=404,
                detail=f"No stalls found for intent: {request.intent}",
            )

        # Get AI recommendation
        result = gemini_client.get_ai_recommendation(
            user_location=request.user_location,
            intent=request.intent,
            stalls=filtered_stalls,
            crowd=crowd,
            event_state=event_state,
            recommendation_counts=dict(recommendation_counts),
        )

        # Track recommendation to balance load
        recommended_id = result.get("stall_id", "")
        recommendation_counts[recommended_id] += 1

        # Decay recommendation counts gradually (prevent unbounded growth)
        if sum(recommendation_counts.values()) > 50:
            for key in recommendation_counts:
                recommendation_counts[key] = max(0, recommendation_counts[key] - 1)

        # Get crowd density for user's section
        user_crowd = next(
            (c for c in crowd if c.get("section") == request.user_location),
            {"density": "medium"},
        )

        return SuggestionResponse(
            recommended_stall=result.get("recommended_stall", "N/A"),
            stall_id=result.get("stall_id", "N/A"),
            estimated_wait_time=float(result.get("estimated_wait_time", 0)),
            reasoning=result.get("reasoning", "No reasoning provided."),
            time_saved=float(result.get("time_saved", 0)),
            crowd_density=user_crowd.get("density", "medium"),
            match_phase=event_state.get("match_phase", "mid"),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating suggestion: {str(e)}")


@app.get("/live-data", response_model=LiveDataResponse, tags=["Data"])
async def get_live_data():
    """
    Fetch all current stall data, crowd densities, and event state
    from Firestore for the live dashboard display.
    """
    try:
        stalls_raw = firebase_client.get_all_stalls()
        crowd_raw = firebase_client.get_all_crowd()
        event_state_raw = firebase_client.get_event_state()

        if not event_state_raw:
            event_state_raw = {"match_phase": "mid", "rush_factor": 5}

        # Convert to Pydantic models with calculated wait times
        stalls = []
        for s in stalls_raw:
            stall = StallData(**s)
            stall.calculate_wait_time()
            stalls.append(stall)

        crowd = [CrowdData(**c) for c in crowd_raw]
        event_state = EventState(**event_state_raw)

        return LiveDataResponse(
            stalls=stalls,
            crowd=crowd,
            event_state=event_state,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching live data: {str(e)}")


@app.post("/simulate-update", tags=["Simulation"])
async def simulate_update(update: SimulationUpdate):
    """
    Update simulation parameters. Accepts manual overrides for queue lengths,
    crowd density, and match phase. Triggers simulation engine if match phase changes.
    """
    try:
        result = simulation.apply_manual_overrides(
            queue_overrides=update.queue_overrides,
            crowd_overrides=update.crowd_overrides,
            match_phase=update.match_phase,
        )

        return {
            "status": "updated",
            "message": "Simulation parameters updated successfully.",
            "data": result,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating simulation: {str(e)}")
