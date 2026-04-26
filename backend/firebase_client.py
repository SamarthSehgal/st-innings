"""
Firebase Firestore client for the AI Stadium Experience Orchestrator.
Handles all database read/write operations for stalls, crowd, and event state.
"""

import firebase_admin
from firebase_admin import credentials, firestore
from backend.config import settings
import os
# ─── Initialization ──────────────────────────────────────────────

_db = None


def get_db():
    """
    Initialize and return the Firestore client.
    Uses lazy initialization to avoid issues during import.
    """
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    global _db
    if _db is None:
        # Only initialize if not already done
        if not firebase_admin._apps:
            cred = credentials.Certificate(os.path.join(BASE_DIR, "firebase_credentials.json"))
            firebase_admin.initialize_app(cred)
        _db = firestore.client()
    return _db


# ─── Stalls Collection ───────────────────────────────────────────

def get_all_stalls() -> list[dict]:
    """Fetch all stall documents from the 'stalls' collection."""
    db = get_db()
    stalls_ref = db.collection("stalls")
    docs = stalls_ref.stream()
    return [doc.to_dict() for doc in docs]


def get_stalls_by_type(stall_type: str) -> list[dict]:
    """Fetch stalls filtered by type (food, restroom, exit)."""
    db = get_db()
    stalls_ref = db.collection("stalls")
    query = stalls_ref.where("type", "==", stall_type.lower())
    docs = query.stream()
    return [doc.to_dict() for doc in docs]


def update_stall(stall_id: str, data: dict) -> None:
    """Update a stall document by stall_id."""
    db = get_db()
    stalls_ref = db.collection("stalls")
    # Query for the document with matching stall_id
    query = stalls_ref.where("stall_id", "==", stall_id).limit(1)
    docs = list(query.stream())
    if docs:
        docs[0].reference.update(data)


# ─── Crowd Collection ────────────────────────────────────────────

def get_all_crowd() -> list[dict]:
    """Fetch all crowd density documents."""
    db = get_db()
    crowd_ref = db.collection("crowd")
    docs = crowd_ref.stream()
    return [doc.to_dict() for doc in docs]


def get_crowd_by_section(section: str) -> dict | None:
    """Fetch crowd density for a specific section."""
    db = get_db()
    crowd_ref = db.collection("crowd")
    query = crowd_ref.where("section", "==", section).limit(1)
    docs = list(query.stream())
    return docs[0].to_dict() if docs else None


def update_crowd(section: str, data: dict) -> None:
    """Update crowd density for a specific section."""
    db = get_db()
    crowd_ref = db.collection("crowd")
    query = crowd_ref.where("section", "==", section).limit(1)
    docs = list(query.stream())
    if docs:
        docs[0].reference.update(data)


# ─── Event State Collection ──────────────────────────────────────

def get_event_state() -> dict | None:
    """Fetch the current event/match state."""
    db = get_db()
    event_ref = db.collection("event_state")
    docs = list(event_ref.stream())
    return docs[0].to_dict() if docs else None


def update_event_state(data: dict) -> None:
    """Update the current event/match state."""
    db = get_db()
    event_ref = db.collection("event_state")
    docs = list(event_ref.stream())
    if docs:
        docs[0].reference.update(data)
    else:
        # Create if doesn't exist
        event_ref.add(data)
