# 🏟️ AI Stadium Experience Orchestrator

An intelligent, fully software-based system that optimizes attendee experience in large-scale sporting venues. Uses simulated real-time data, Gemini AI, and Firebase Firestore to recommend optimal stalls, minimize waiting times, and distribute crowd load intelligently.

---

## 🏗️ Architecture

```
┌──────────────────┐     HTTP      ┌──────────────────┐     SDK      ┌──────────────────┐
│   Streamlit UI   │ ◄──────────► │  FastAPI Backend  │ ◄──────────► │ Firebase Firestore│
│   (Frontend)     │              │  + Gemini AI      │              │   (Database)      │
│   Port: 8501     │              │  Port: 8000       │              │                   │
└──────────────────┘              └──────────────────┘              └──────────────────┘
```

**Stack:** Python · FastAPI · Streamlit · Firebase Firestore · Google Gemini AI

---

## 📋 Prerequisites

- **Python 3.11+** installed
- **Firebase Project** with Firestore enabled
- **Google Cloud Project** with Vertex AI API enabled (set up via `gcloud auth application-default login`)
- **Firebase Service Account Key** (JSON file)

---

## 🚀 Setup Instructions

### Step 1: Clone & Navigate

```bash
cd "1st innings"
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r backend/requirements.txt
pip install -r frontend/requirements.txt
```

### Step 4: Configure Environment Variables

```bash
# Copy the template
cp .env.example .env
```

Edit `.env` and fill in your values:

```env
GCP_PROJECT_ID=your_gcp_project_id
GCP_LOCATION=asia-south1
FIREBASE_CREDENTIALS_PATH=./firebase_credentials.json
```

### Step 5: Add Firebase Credentials

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project → **Project Settings** → **Service Accounts**
3. Click **Generate New Private Key**
4. Save the downloaded JSON file as `firebase_credentials.json` in the project root

### Step 6: Seed the Database

```bash
python -m backend.seed_data
```

This populates Firestore with:
- 7 stalls (3 food, 2 restroom, 2 exit)
- 3 crowd sections (A, B, C)
- Initial event state (mid phase)

### Step 7: Start the Backend

```bash
python -m backend.main
```

The FastAPI server starts at `http://localhost:8000`. Check the docs at `http://localhost:8000/docs`.

### Step 8: Start the Frontend

Open a **new terminal** (keep backend running):

```bash
streamlit run frontend/app.py
```

The Streamlit dashboard opens at `http://localhost:8501`.

---

## 🎮 Demo Scenarios

### Scenario 1: High Crowd at Stall A → Recommend Stall B
1. Use the sidebar sliders to set **Burger Junction** queue to **50+**
2. Keep **Pizza Palace** and **Noodle Box** queues low
3. Select **Section A** as your location, intent = **Food**
4. Click **Get Smart Suggestion** → AI recommends a less crowded stall

### Scenario 2: Timeout Phase → Predict Surge
1. Change **Match Phase** to **timeout** in the sidebar
2. Click **Auto-Simulate Tick** → queues surge by 10-20
3. Get a suggestion → AI factors in the predicted surge

### Scenario 3: Location-Based Recommendations
1. Set location to **Section C**, intent = **Restroom**
2. Get suggestion → AI recommends closest option factoring travel time
3. Change to **Section A** → recommendation changes

### Scenario 4: Dynamic Slider Updates
1. Adjust queue sliders for individual stalls
2. Change crowd density dropdowns per section
3. Click **Apply Simulation Update** → data reflects immediately

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Health check |
| `GET`  | `/live-data` | All stalls + crowd + event state |
| `POST` | `/get-suggestion` | AI recommendation |
| `POST` | `/simulate-update` | Update simulation params |

### Example: Get Suggestion

```bash
curl -X POST http://localhost:8000/get-suggestion \
  -H "Content-Type: application/json" \
  -d '{"user_location": "Section A", "intent": "Food"}'
```

### Example: Live Data

```bash
curl http://localhost:8000/live-data
```

---

## ☁️ Cloud Run Deployment

### Build & Deploy

```bash
# Build the Docker image
docker build -t stadium-ai-backend ./backend

# Tag for Google Container Registry
docker tag stadium-ai-backend gcr.io/YOUR_PROJECT_ID/stadium-ai-backend

# Push to GCR
docker push gcr.io/YOUR_PROJECT_ID/stadium-ai-backend

# Deploy to Cloud Run
gcloud run deploy stadium-ai-backend \
  --image gcr.io/YOUR_PROJECT_ID/stadium-ai-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GCP_PROJECT_ID=YOUR_PROJECT_ID \
  --set-env-vars GCP_LOCATION=asia-south1 \
  --set-env-vars FIREBASE_CREDENTIALS_PATH=/app/firebase_credentials.json
```

> **Note:** For Cloud Run, embed the Firebase credentials JSON as a secret or mount it via Secret Manager.

---

## 📁 Project Structure

```
1st innings/
├── backend/
│   ├── __init__.py           # Package init
│   ├── main.py               # FastAPI app + endpoints
│   ├── config.py             # Environment configuration
│   ├── models.py             # Pydantic data models
│   ├── firebase_client.py    # Firestore CRUD operations
│   ├── gemini_client.py      # Gemini AI integration
│   ├── simulation.py         # Queue/crowd simulation engine
│   ├── seed_data.py          # Database seeding script
│   ├── requirements.txt      # Backend dependencies
│   └── Dockerfile            # Cloud Run container
├── frontend/
│   ├── app.py                # Streamlit dashboard
│   └── requirements.txt      # Frontend dependencies
├── .env.example              # Environment variable template
└── README.md                 # This file
```

---

## 🧠 How It Works

1. **Simulation Engine** adjusts queue lengths based on match phase (timeout = surge, mid = drain)
2. **Firebase Firestore** stores all stall, crowd, and event state data
3. **Gemini AI** analyzes the full context (queues, travel time, crowd density, match phase) and recommends the optimal stall
4. **Load Balancing** tracks recommendation counts and penalizes over-recommended stalls
5. **Streamlit UI** provides real-time visualization and simulation controls

---

## 📄 License

MIT — Built for demonstration purposes.
