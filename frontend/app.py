"""
AI Stadium Experience Orchestrator — Streamlit Frontend

Interactive dashboard for managing and visualizing stadium crowd data,
getting AI-powered stall recommendations, and controlling the simulation.

Usage:
    streamlit run frontend/app.py
"""

import streamlit as st
import requests
import pandas as pd
import time

# ─── Configuration ────────────────────────────────────────────────

BACKEND_URL = "https://stadium-ai-backend-1071248560694.asia-south1.run.app"

# ─── Page Configuration ──────────────────────────────────────────

st.set_page_config(
    page_title="🏟️ AI Stadium Experience Orchestrator",
    page_icon="🏟️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom Styling ───────────────────────────────────────────────

st.markdown("""
<style>
    /* ── Global Theme ── */
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #1a1a2e 50%, #16213e 100%);
    }

    /* ── Header Styling ── */
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem;
        font-weight: 800;
        text-align: center;
        margin-bottom: 0.2rem;
        font-family: 'Inter', sans-serif;
    }
    .sub-header {
        text-align: center;
        color: #a0aec0;
        font-size: 1.05rem;
        margin-bottom: 2rem;
        font-family: 'Inter', sans-serif;
    }

    /* ── Card Styling ── */
    .metric-card {
        background: rgba(255,255,255,0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.15);
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #667eea;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #a0aec0;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* ── Recommendation Card ── */
    .recommendation-card {
        background: linear-gradient(135deg, rgba(102,126,234,0.15) 0%, rgba(118,75,162,0.15) 100%);
        border: 1px solid rgba(102,126,234,0.3);
        border-radius: 16px;
        padding: 2rem;
        margin: 1rem 0;
    }
    .recommendation-title {
        font-size: 1.5rem;
        font-weight: 700;
        color: #667eea;
        margin-bottom: 0.5rem;
    }
    .reasoning-text {
        color: #cbd5e0;
        font-size: 1rem;
        line-height: 1.6;
    }
    .time-saved {
        background: rgba(72, 187, 120, 0.2);
        border: 1px solid rgba(72, 187, 120, 0.4);
        border-radius: 8px;
        padding: 0.5rem 1rem;
        display: inline-block;
        color: #48bb78;
        font-weight: 600;
        margin-top: 0.5rem;
    }

    /* ── Density Badges ── */
    .density-low {
        background: rgba(72, 187, 120, 0.2);
        color: #48bb78;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .density-medium {
        background: rgba(237, 137, 54, 0.2);
        color: #ed8936;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .density-high {
        background: rgba(245, 101, 101, 0.2);
        color: #f56565;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }

    /* ── Phase Badges ── */
    .phase-badge {
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .phase-start { background: rgba(66, 153, 225, 0.2); color: #4299e1; }
    .phase-mid { background: rgba(72, 187, 120, 0.2); color: #48bb78; }
    .phase-timeout { background: rgba(245, 101, 101, 0.2); color: #f56565; }
    .phase-end { background: rgba(237, 137, 54, 0.2); color: #ed8936; }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: rgba(15, 12, 41, 0.95);
        border-right: 1px solid rgba(255,255,255,0.05);
    }

    /* ── Table Styling ── */
    .dataframe {
        border-radius: 12px !important;
    }

    /* ── Button Override ── */
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.6rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }

    /* ── Divider ── */
    .section-divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(102,126,234,0.3), transparent);
        margin: 2rem 0;
    }
</style>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
""", unsafe_allow_html=True)


# ─── Helper Functions ─────────────────────────────────────────────

def fetch_live_data():
    """Fetch live data from the backend API."""
    try:
        resp = requests.get(f"{BACKEND_URL}/live-data", timeout=5)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to backend. Make sure the FastAPI server is running on port 8000.")
        return None
    except Exception as e:
        st.error(f"⚠️ Error fetching data: {e}")
        return None


def get_suggestion(user_location: str, intent: str):
    """Get AI suggestion from backend."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/get-suggestion",
            json={"user_location": user_location, "intent": intent},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot connect to backend.")
        return None
    except Exception as e:
        st.error(f"⚠️ Error: {e}")
        return None


def send_simulation_update(payload: dict):
    """Send simulation update to backend."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/simulate-update",
            json=payload,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        st.error(f"⚠️ Error updating simulation: {e}")
        return None


def format_time(seconds: float) -> str:
    """Format seconds into a human-readable string."""
    if seconds < 60:
        return f"{seconds:.0f}s"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}m {secs}s"


def density_badge(density: str) -> str:
    """Return HTML for a density badge."""
    return f'<span class="density-{density}">{density.upper()}</span>'


def phase_badge(phase: str) -> str:
    """Return HTML for a phase badge."""
    return f'<span class="phase-badge phase-{phase}">🏏 {phase.upper()}</span>'


# ─── Main Layout ──────────────────────────────────────────────────

# Header
st.markdown('<h1 class="main-header">🏟️ AI Stadium Experience Orchestrator</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Intelligent crowd management powered by Gemini AI — Real-time recommendations to minimize wait times</p>', unsafe_allow_html=True)

# Fetch live data
live_data = fetch_live_data()

if live_data:
    stalls = live_data.get("stalls", [])
    crowd = live_data.get("crowd", [])
    event_state = live_data.get("event_state", {})

    # ─── Sidebar: Simulation Controls ─────────────────────────────
    with st.sidebar:
        st.markdown("## 🎮 Simulation Controls")
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        # Match Phase Control
        st.markdown("### 🏏 Match Phase")
        current_phase = event_state.get("match_phase", "mid")
        phases = ["start", "mid", "timeout", "end"]
        new_phase = st.selectbox(
            "Select match phase",
            phases,
            index=phases.index(current_phase) if current_phase in phases else 1,
            key="match_phase_select",
        )

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        # Queue Length Sliders
        st.markdown("### 📊 Queue Length Override")
        queue_overrides = {}
        for stall in stalls:
            sid = stall["stall_id"]
            name = stall["name"]
            current_q = stall["queue_length"]
            new_q = st.slider(
                f"{name}",
                min_value=0,
                max_value=80,
                value=current_q,
                key=f"queue_{sid}",
            )
            if new_q != current_q:
                queue_overrides[sid] = new_q

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        # Crowd Density Override
        st.markdown("### 👥 Crowd Density Override")
        crowd_overrides = {}
        density_options = ["low", "medium", "high"]
        for c in crowd:
            section = c["section"]
            current_d = c["density"]
            new_d = st.selectbox(
                f"{section}",
                density_options,
                index=density_options.index(current_d) if current_d in density_options else 1,
                key=f"crowd_{section}",
            )
            if new_d != current_d:
                crowd_overrides[section] = new_d

        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        # Apply Simulation Button
        if st.button("🔄 Apply Simulation Update", use_container_width=True):
            payload = {}
            if queue_overrides:
                payload["queue_overrides"] = queue_overrides
            if crowd_overrides:
                payload["crowd_overrides"] = crowd_overrides
            if new_phase != current_phase:
                payload["match_phase"] = new_phase

            if payload:
                result = send_simulation_update(payload)
                if result:
                    st.success("✅ Simulation updated!")
                    time.sleep(0.5)
                    st.rerun()
            else:
                st.info("No changes to apply.")

        # Auto-simulate button
        if st.button("⚡ Auto-Simulate Tick", use_container_width=True):
            result = send_simulation_update({"match_phase": new_phase})
            if result:
                st.success(f"✅ Simulated tick for phase: {new_phase}")
                time.sleep(0.5)
                st.rerun()

    # ─── Top Metrics Row ──────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)

    total_queue = sum(s["queue_length"] for s in stalls)
    avg_wait = sum(
        (s["queue_length"] * s["avg_prep_time"]) / max(s["active_staff"], 1)
        for s in stalls
    ) / max(len(stalls), 1)
    max_queue_stall = max(stalls, key=lambda s: s["queue_length"])

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Queue</div>
            <div class="metric-value">{total_queue}</div>
            <div style="color: #a0aec0; font-size: 0.8rem;">people across all stalls</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Avg Wait Time</div>
            <div class="metric-value">{format_time(avg_wait)}</div>
            <div style="color: #a0aec0; font-size: 0.8rem;">across all stalls</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Busiest Stall</div>
            <div class="metric-value" style="font-size: 1.3rem;">{max_queue_stall['name']}</div>
            <div style="color: #a0aec0; font-size: 0.8rem;">{max_queue_stall['queue_length']} in queue</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        phase = event_state.get("match_phase", "mid")
        rush = event_state.get("rush_factor", 5)
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Match Phase</div>
            <div style="margin: 0.5rem 0;">{phase_badge(phase)}</div>
            <div style="color: #a0aec0; font-size: 0.8rem;">Rush factor: {rush}/10</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ─── Main Content: Two Columns ────────────────────────────────
    left_col, right_col = st.columns([1, 1])

    # ── Left Column: AI Suggestion ────────────────────────────────
    with left_col:
        st.markdown("## 🤖 Get AI Recommendation")

        user_location = st.selectbox(
            "📍 Your Location",
            ["Section A", "Section B", "Section C"],
            key="user_location",
        )

        intent = st.selectbox(
            "🎯 What do you need?",
            ["Food", "Restroom", "Exit"],
            key="user_intent",
        )

        if st.button("✨ Get Smart Suggestion", use_container_width=True):
            with st.spinner("🧠 AI is analyzing stadium data..."):
                suggestion = get_suggestion(user_location, intent)

            if suggestion:
                st.markdown(f"""
                <div class="recommendation-card">
                    <div class="recommendation-title">
                        🎯 Recommended: {suggestion['recommended_stall']}
                    </div>
                    <div class="reasoning-text">
                        {suggestion['reasoning']}
                    </div>
                    <div style="margin-top: 1rem;">
                        <span class="time-saved">
                            ⏱️ Est. Wait: {format_time(suggestion['estimated_wait_time'])}
                        </span>
                        &nbsp;&nbsp;
                        <span class="time-saved">
                            💨 Time Saved: {format_time(suggestion['time_saved'])}
                        </span>
                    </div>
                    <div style="margin-top: 0.8rem; color: #a0aec0; font-size: 0.85rem;">
                        📍 Your section density: {density_badge(suggestion.get('crowd_density', 'medium'))}
                        &nbsp; | &nbsp; 🏏 Phase: {phase_badge(suggestion.get('match_phase', 'mid'))}
                    </div>
                </div>
                """, unsafe_allow_html=True)

    # ── Right Column: Live Stall Table ────────────────────────────
    with right_col:
        st.markdown("## 📊 Live Stall Status")

        # Build DataFrame for display
        table_data = []
        for s in stalls:
            staff = max(s["active_staff"], 1)
            wait = (s["queue_length"] * s["avg_prep_time"]) / staff
            table_data.append({
                "🏪 Stall": s["name"],
                "📍 Location": s["location"],
                "🏷️ Type": s["type"].capitalize(),
                "👥 Queue": s["queue_length"],
                "⏱️ Avg Prep": f"{s['avg_prep_time']}s",
                "👨‍🍳 Staff": s["active_staff"],
                "⏳ Wait Time": format_time(wait),
            })

        df = pd.DataFrame(table_data)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=320,
        )

        # Crowd Density Section
        st.markdown("### 👥 Crowd Density by Section")
        crowd_cols = st.columns(len(crowd))
        for i, c in enumerate(crowd):
            with crowd_cols[i]:
                density = c["density"]
                emoji = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(density, "⚪")
                st.markdown(f"""
                <div class="metric-card" style="text-align: center;">
                    <div style="font-size: 1.5rem;">{emoji}</div>
                    <div style="color: #e2e8f0; font-weight: 600;">{c['section']}</div>
                    <div>{density_badge(density)}</div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # ─── Bottom Section: Stall Comparison Chart ───────────────────
    st.markdown("## 📈 Queue Length Comparison")

    chart_data = pd.DataFrame({
        "Stall": [s["name"] for s in stalls],
        "Queue Length": [s["queue_length"] for s in stalls],
    }).set_index("Stall")

    st.bar_chart(chart_data, color="#667eea")

    # Wait Time Comparison
    st.markdown("## ⏳ Estimated Wait Time Comparison")
    wait_data = pd.DataFrame({
        "Stall": [s["name"] for s in stalls],
        "Wait Time (seconds)": [
            (s["queue_length"] * s["avg_prep_time"]) / max(s["active_staff"], 1)
            for s in stalls
        ],
    }).set_index("Stall")

    st.bar_chart(wait_data, color="#764ba2")

else:
    # ── Fallback: Backend not connected ───────────────────────────
    st.markdown("""
    <div class="recommendation-card" style="text-align: center;">
        <div class="recommendation-title">⚠️ Backend Not Connected</div>
        <div class="reasoning-text">
            Make sure the FastAPI backend is running on <code>http://localhost:8000</code>
            <br><br>
            <strong>Quick Start:</strong><br>
            <code>cd "1st innings"</code><br>
            <code>python -m backend.main</code>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ─── Footer ───────────────────────────────────────────────────────
st.markdown("""
<div style="text-align: center; color: #4a5568; margin-top: 3rem; padding: 1rem; 
    border-top: 1px solid rgba(255,255,255,0.05);">
    <p style="font-size: 0.85rem;">
        🏟️ AI Stadium Experience Orchestrator • Powered by Gemini AI & Firebase
    </p>
</div>
""", unsafe_allow_html=True)
