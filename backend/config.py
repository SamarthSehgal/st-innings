"""
Configuration module for AI Stadium Experience Orchestrator.
Loads environment variables for Firebase and Gemini API credentials.
"""

import os
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))


class Settings:
    """Application settings loaded from environment variables."""

    # GCP Project Configuration for Vertex AI
    GCP_PROJECT_ID: str = os.getenv("GCP_PROJECT_ID", "")
    GCP_LOCATION: str = os.getenv("GCP_LOCATION", "us-central1")

    # Path to Firebase service account JSON credentials
    FIREBASE_CREDENTIALS_PATH: str = os.getenv(
        "FIREBASE_CREDENTIALS_PATH",
        os.path.join(os.path.dirname(__file__), "..", "st-innings/backend/st-innings-494411-firebase-adminsdk-fbsvc-09ce6283ac.json"),
    )

    # Gemini model to use for AI recommendations
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-001")

    # Backend host/port
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))


settings = Settings()
