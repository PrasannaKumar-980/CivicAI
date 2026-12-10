# CivicAI

CivicAI is an AI-powered integrated government citizen services and intelligence platform.

## Project structure

- `backend/` - FastAPI backend, database models, RAG pipeline, and agent workflows.
- `frontend/` - React Vite application for citizens, officers, and administrators.
- `backend/venv/` - Local Python virtual environment.

## Backend setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

## Day 1 status

Day 1 establishes the local toolchain and project baseline. Backend services, PostgreSQL, authentication, AI integration, and frontend feature pages are implemented in later development phases.
