# Backend (Flask)

A minimal Flask application for the finance intelligence system backend.

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

The app will be available at `http://localhost:5000`

### Routes
- `GET /` - Status check
- `GET /health` - Health check endpoint
