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
uvicorn app.main:app --reload
```

The local `backend/.env` contains development settings. Use `.env.example` as a reference when configuring another environment. Keep real secrets in `.env`, which is ignored by Git.

API endpoints:

- `GET /` - Application status.
- `GET /api/v1/health/` - Health check.
- `GET /api/v1/health/details` - Application and version details.
- `/docs` - Interactive Swagger documentation.
- `/redoc` - ReDoc API documentation.

## Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

The development frontend origin is configured as `http://localhost:5173` for backend CORS.

## Current status

Day 1 established the local toolchain and project baseline. Day 2 adds the FastAPI application, configurable settings, CORS, health-check endpoints, and API documentation. Database integration, authentication, AI features, and frontend feature pages are upcoming modules.
