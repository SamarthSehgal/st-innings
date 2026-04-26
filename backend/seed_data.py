"""
Seed script for populating Firebase Firestore with initial demo data.

Run this once to set up the database with realistic stall, crowd,
and event state data for the AI Stadium Experience Orchestrator.

Usage:
    python -m backend.seed_data
"""

import firebase_admin
from firebase_admin import credentials, firestore
from backend.config import settings


def seed_firestore():
    """Populate Firestore with initial demo data."""

    # Initialize Firebase
    if not firebase_admin._apps:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred)

    db = firestore.client()

    # ─── Stalls Collection ────────────────────────────────────────
    stalls = [
        {
            "stall_id": "food_a1",
            "name": "Burger Junction",
            "type": "food",
            "location": "Section A",
            "queue_length": 12,
            "avg_prep_time": 45,
            "active_staff": 3,
        },
        {
            "stall_id": "food_b1",
            "name": "Pizza Palace",
            "type": "food",
            "location": "Section B",
            "queue_length": 8,
            "avg_prep_time": 60,
            "active_staff": 2,
        },
        {
            "stall_id": "food_c1",
            "name": "Noodle Box",
            "type": "food",
            "location": "Section C",
            "queue_length": 5,
            "avg_prep_time": 30,
            "active_staff": 2,
        },
        {
            "stall_id": "restroom_a1",
            "name": "Restroom A",
            "type": "restroom",
            "location": "Section A",
            "queue_length": 15,
            "avg_prep_time": 20,
            "active_staff": 4,
        },
        {
            "stall_id": "restroom_b1",
            "name": "Restroom B",
            "type": "restroom",
            "location": "Section B",
            "queue_length": 6,
            "avg_prep_time": 20,
            "active_staff": 3,
        },
        {
            "stall_id": "exit_a1",
            "name": "Exit Gate North",
            "type": "exit",
            "location": "Section A",
            "queue_length": 3,
            "avg_prep_time": 10,
            "active_staff": 2,
        },
        {
            "stall_id": "exit_c1",
            "name": "Exit Gate South",
            "type": "exit",
            "location": "Section C",
            "queue_length": 7,
            "avg_prep_time": 10,
            "active_staff": 2,
        },
    ]

    print("📦 Seeding stalls collection...")
    # Clear existing stalls
    for doc in db.collection("stalls").stream():
        doc.reference.delete()
    # Add new stalls
    for stall in stalls:
        db.collection("stalls").add(stall)
        print(f"   ✅ Added: {stall['name']} ({stall['stall_id']})")

    # ─── Crowd Collection ─────────────────────────────────────────
    crowd_data = [
        {"section": "Section A", "density": "high"},
        {"section": "Section B", "density": "medium"},
        {"section": "Section C", "density": "low"},
    ]

    print("\n👥 Seeding crowd collection...")
    for doc in db.collection("crowd").stream():
        doc.reference.delete()
    for crowd in crowd_data:
        db.collection("crowd").add(crowd)
        print(f"   ✅ Added: {crowd['section']} → {crowd['density']}")

    # ─── Event State Collection ───────────────────────────────────
    event_state = {
        "match_phase": "mid",
        "rush_factor": 5,
    }

    print("\n🏟️  Seeding event_state collection...")
    for doc in db.collection("event_state").stream():
        doc.reference.delete()
    db.collection("event_state").add(event_state)
    print(f"   ✅ Match phase: {event_state['match_phase']}, Rush factor: {event_state['rush_factor']}")

    print("\n🎉 Firestore seeding complete! Database is ready.")


if __name__ == "__main__":
    seed_firestore()
