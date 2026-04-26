"""
Pydantic models for request/response validation.
Defines the data contracts for all API endpoints.
"""

from pydantic import BaseModel, Field
from typing import Optional


# ─── Request Models ───────────────────────────────────────────────

class SuggestionRequest(BaseModel):
    """Request body for POST /get-suggestion."""
    user_location: str = Field(..., description="User's current section (e.g., Section A)")
    intent: str = Field(..., description="User's intent: Food, Restroom, or Exit")


class SimulationUpdate(BaseModel):
    """Request body for POST /simulate-update."""
    # Optional stall queue overrides: { stall_id: new_queue_length }
    queue_overrides: Optional[dict[str, int]] = Field(
        default=None,
        description="Manual queue length overrides per stall_id",
    )
    # Optional crowd density overrides: { section: density }
    crowd_overrides: Optional[dict[str, str]] = Field(
        default=None,
        description="Manual crowd density overrides per section",
    )
    # Optional match phase update
    match_phase: Optional[str] = Field(
        default=None,
        description="New match phase: start, mid, timeout, or end",
    )


# ─── Data Models ──────────────────────────────────────────────────

class StallData(BaseModel):
    """Represents a single stall's data from Firestore."""
    stall_id: str
    name: str
    type: str  # food, restroom, exit
    location: str
    queue_length: int
    avg_prep_time: int  # seconds
    active_staff: int
    wait_time: float = 0.0  # calculated field

    def calculate_wait_time(self) -> float:
        """Calculate estimated wait time in seconds."""
        if self.active_staff <= 0:
            return float("inf")
        self.wait_time = (self.queue_length * self.avg_prep_time) / self.active_staff
        return self.wait_time


class CrowdData(BaseModel):
    """Represents crowd density for a stadium section."""
    section: str
    density: str  # low, medium, high


class EventState(BaseModel):
    """Represents the current match/event state."""
    match_phase: str  # start, mid, timeout, end
    rush_factor: int  # 1-10 scale


# ─── Response Models ─────────────────────────────────────────────

class SuggestionResponse(BaseModel):
    """Response body for POST /get-suggestion."""
    recommended_stall: str
    stall_id: str
    estimated_wait_time: float  # seconds
    reasoning: str
    time_saved: float  # seconds compared to worst option
    crowd_density: str
    match_phase: str


class LiveDataResponse(BaseModel):
    """Response body for GET /live-data."""
    stalls: list[StallData]
    crowd: list[CrowdData]
    event_state: EventState
