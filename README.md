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

## PostgreSQL database

Install and start PostgreSQL, create a database named `civicai`, then set your local connection string in `backend/.env`:

```text
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/civicai
```

Replace `YOUR_PASSWORD` with your local PostgreSQL password. Never commit `backend/.env`.
From the `backend/` directory, create the initial tables and run the idempotent department CRUD check:

```powershell
python create_tables.py
python test_database.py
```

The database health endpoint is `GET /api/v1/database/check`. When `DATABASE_URL` is not configured, it returns HTTP 503 with a configuration message; the rest of the API remains available.

Run the local ORM CRUD and relationship tests, which use an in-memory SQLite database and do not require PostgreSQL:

```powershell
python -m unittest discover -s tests
```

## Authentication

The backend uses Argon2 password hashes and signed JWT access tokens. The ignored local `backend/.env` has a generated secret; for another environment, generate a unique key with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and set `JWT_SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES` from `.env.example`.

- `POST /api/v1/auth/register` creates citizen accounts only.
- `POST /api/v1/auth/login` returns a bearer token.
- `GET /api/v1/users/me` returns the database-backed current user's profile and requires a valid bearer token.
- `require_roles(...)` provides role checks for protected routes; the role is checked against the database user, not trusted from token claims.

## Current status

Day 1 established the local toolchain and project baseline. Day 2 added the FastAPI application, configurable settings, CORS, health-check endpoints, and API documentation. Day 3 added SQLAlchemy models, database sessions, and a database health endpoint. Day 4 adds registration, login, Argon2 password hashing, JWT authentication, and role-based dependencies. AI features and frontend feature pages are upcoming modules.
