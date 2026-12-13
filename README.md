# CivicAI

## Project overview

CivicAI is a React and FastAPI platform for citizen services, government
application tracking, and administrative reporting. It combines PostgreSQL
records with approved service and scheme information. AI output is advisory;
CivicAI does not make official eligibility, approval, rejection, or enforcement
decisions, and it does not claim to submit forms to external government
systems.

### Problem statement and objectives

Government information and service workflows can be difficult to discover and
track in one place. CivicAI aims to provide a single accessible portal for
service discovery, complaint and application tracking, authorized staff
workflows, and aggregate operational reporting while minimizing unnecessary
exposure of personal data.

### Key features

- Citizen registration, authentication, complaints, status history, and
  notifications.
- Verified government scheme and service directories, with source references
  and non-binding scheme eligibility assessments.
- Scheme application tracking and assigned-officer review workflows.
- Private supporting-document upload, review, replacement, and authorized
  download.
- Government service requests, assignment, additional-information exchange,
  processing history, and request documents.
- A grounded citizen assistant using approved active scheme and service
  records.
- Admin-only complaint analytics and cross-module government intelligence,
  including aggregate CSV export.

### Technology stack and architecture

- **Frontend:** React 19, Vite, Axios, and Oxlint.
- **Backend:** Python 3.13, FastAPI, Pydantic, SQLAlchemy 2, and Uvicorn.
- **Database:** PostgreSQL 16 for deployment; SQLite is used by the default
  automated test suite.
- **AI:** Google Gemini through the existing bounded service layer.
- **Private files:** Local filesystem storage behind an application storage
  abstraction; Docker Compose uses a private named volume.

```mermaid
flowchart LR
    Browser[Citizen / Officer / Admin browser] --> Web[React application]
    Web --> Proxy[Nginx reverse proxy]
    Proxy --> API[FastAPI API]
    API --> Services[Domain and analytics services]
    Services --> ORM[SQLAlchemy]
    ORM --> PG[(PostgreSQL)]
    Services --> Files[(Private document storage)]
    Services --> Scanner[Optional malware scanner]
    Services --> Gemini[Gemini: approved-source answers or aggregate-only ranking]
```

```mermaid
flowchart TD
    Citizen[Citizen] --> Catalog[Browse schemes and services]
    Catalog --> Eligibility[Optional non-binding eligibility assessment]
    Catalog --> Complaint[Submit complaint]
    Catalog --> Application[Create and submit application tracking record]
    Catalog --> Request[Create and submit service request]
    Application --> PrivateDocs[Upload private supporting documents]
    Request --> PrivateDocs
    Complaint --> Officer[Authorized officer review]
    Application --> Officer
    Request --> Officer
    Officer --> History[Append-only status and review history]
    History --> Inbox[Citizen notifications]
    Admin[Administrator] --> CatalogAdmin[Manage departments, schemes, and services]
    Admin --> Assignment[Assign officers and monitor workflows]
    Admin --> Intelligence[Aggregate government intelligence]
```

### User roles

- **Citizen:** manages their own complaints, applications, service requests,
  documents, notifications, and assistant queries.
- **Officer:** processes authorized department or assigned work and records
  public status messages separately from internal remarks.
- **Administrator:** manages catalogs and assignments and views cross-module
  aggregate intelligence and authorized audit history.

### Database architecture

SQLAlchemy models cover users, departments, complaints, government schemes and
services, status histories, notifications, scheme applications and documents,
and service requests and documents. Foreign keys, unique constraints, checks,
and indexes enforce key relationships and lifecycle invariants. Day 5 through
Day 19 PostgreSQL migration scripts are listed in the database section below.
Government intelligence is computed from SQL aggregates and adds no tables.

## Project structure

- `backend/` - FastAPI backend, models, SQL migrations, services, and tests.
- `frontend/` - React Vite application for citizens, officers, and administrators.
- `docker-compose.yml` - Local PostgreSQL, API, and frontend orchestration.
- `backend/Dockerfile` and `frontend/Dockerfile` - production-oriented image builds.

## Backend setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The local `backend/.env` contains development settings. Use `.env.example` as a reference when configuring another environment. Keep real secrets in `.env`, which is ignored by Git.

For a local backend, copy `backend/.env.example` to `backend/.env`, set a
unique `JWT_SECRET_KEY`, configure `DATABASE_URL` for PostgreSQL, then start
Uvicorn from `backend/`. Do not reuse example values in a deployed environment.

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

Install PostgreSQL 16, create a database named `civicai`, then set your local
connection string in `backend/.env`:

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

Run the local unit and HTTP integration tests, which use an in-memory SQLite database and do not require PostgreSQL:

```powershell
pip install -r requirements-dev.txt
python -m unittest discover -s tests
```

For an existing PostgreSQL database, apply `backend/migrations/day5_grievances.sql`
and then `backend/migrations/day6_schemes.sql` before deploying. The SQLite
integration tests do not validate PostgreSQL migrations.

The migration contract tests verify that both scripts remain synchronized with
the complaint, complaint-history, and government-scheme SQLAlchemy models and
use idempotent PostgreSQL statements. Apply and rerun the scripts against a
throwaway PostgreSQL database before promoting migration changes.

## Authentication

The backend uses Argon2 password hashes and signed JWT access tokens. The ignored local `backend/.env` has a generated secret; for another environment, generate a unique key with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and set `JWT_SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES` from `.env.example`.

- `POST /api/v1/auth/register` creates citizen accounts only.
- `POST /api/v1/auth/login` returns a bearer token.
- `GET /api/v1/users/me` returns the database-backed current user's profile and requires a valid bearer token.
- `require_roles(...)` provides role checks for protected routes; the role is checked against the database user, not trusted from token claims.

## Grievance management

All complaint endpoints require a bearer token. Citizens can access only their
own complaints; officers and administrators can review complaints and update
their status. New complaints receive a tracking number and an initial status
history record. Department classification is a local keyword-based
recommendation; it does not set the approved `department_id`. Only an officer
or administrator can update status.

- `POST /api/v1/complaints/` submits a complaint.
- `GET /api/v1/complaints/` lists the signed-in citizen's complaints (or all for officers and administrators).
- `GET /api/v1/complaints/{id}` and `/track/{tracking_number}` retrieve a complaint.
- `GET /api/v1/complaints/{id}/history` returns its status audit trail.
- `PATCH /api/v1/complaints/{id}/status` records an officer/admin status change.

The classifier currently runs locally; complaint content is not sent to an
external AI provider. For an existing PostgreSQL database, apply
`backend/migrations/day5_grievances.sql` once before deployment. For a new
database, `python create_tables.py` creates the current schema.

## Government schemes

Scheme discovery is public and returns active records only. Scheme creation,
updates, and deactivation require a database-backed `admin` account. Scheme
records are not seeded with sample or generated claims: admins must enter
details taken from an official government source and provide its HTTPS URL.

- `POST /api/v1/schemes/` creates a scheme (admin).
- `GET /api/v1/schemes/` lists active schemes; optional `category`, `offset`, and `limit` filters are supported.
- `GET /api/v1/schemes/search?q=...&category=...` searches scheme names and categories.
- `GET /api/v1/schemes/{id}` returns an active scheme.
- `PUT /api/v1/schemes/{id}` updates or reactivates a record (admin).
- `DELETE /api/v1/schemes/{id}` deactivates a record (admin).

Public responses include `verification_status`: `verified` when the official
source was checked within 180 days, `outdated` when the last verification is
older than 180 days, and `unverified` when no verification date is recorded.
Apply `backend/migrations/day6_schemes.sql` once to an existing PostgreSQL
database before deployment. `python create_tables.py` includes the scheme
table for new databases.

## Scheme eligibility and update history

Scheme records can include transparent structured eligibility rules. Supported
rules are `min_age`, `max_age`, `max_annual_income`, `allowed_states`,
`allowed_genders`, and `allowed_categories`. Unknown or absent rules are
treated as needs-review rather than guaranteed eligibility.

- `POST /api/v1/schemes/{scheme_id}/eligibility` accepts an authenticated
  synthetic profile and returns matched, missing, and needs-review criteria.
- The assessment is non-binding and never stores the submitted profile.
- `GET /api/v1/schemes/{scheme_id}/history` is admin-only and returns scheme
  create/update/deactivate audit snapshots.
- Scheme source URLs must use HTTPS and remain the official application
  reference.

Apply `backend/migrations/day14_scheme_eligibility.sql` once to an existing
PostgreSQL database. New databases include eligibility rules and update history
through `python create_tables.py`.

## Government service directory

The directory reuses the complaint `Department` model and adds department
soft-deactivation, official-source-backed service records, and admin audit
history. Department and service records are never hard-deleted. Citizens,
officers, and admins need authentication to browse active services and
departments; catalog create/update/deactivate and history access are
admin-only. Services require an active department and an HTTPS official source.

- `GET /api/v1/services/` lists active services; optional `q`, `category`,
  `department_id`, `offset`, and `limit` filters are supported.
- `GET /api/v1/services/{service_id}` returns an active service and department
  summary.
- `GET /api/v1/services/departments` lists active departments.
- `POST /api/v1/services/`, `PUT /api/v1/services/{service_id}`, and
  `DELETE /api/v1/services/{service_id}` create, update/reactivate, and
  deactivate services (admin).
- `POST /api/v1/services/departments`,
  `PUT /api/v1/services/departments/{department_id}`, and
  `DELETE /api/v1/services/departments/{department_id}` manage departments
  without deleting rows referenced by complaints or officers (admin).
- `GET /api/v1/services/admin` and
  `GET /api/v1/services/departments/admin` list all catalog records for admins.
- `GET /api/v1/services/{service_id}/history` and
  `GET /api/v1/services/departments/{department_id}/history` expose audit
  snapshots to admins only.

Apply `backend/migrations/day16_service_directory.sql` once to an existing
PostgreSQL database. New databases include the directory through
`python create_tables.py`.

## Scheme application tracking

CivicAI can create a tracking record for an active scheme, record its
submission-for-review date, provide an authorized officer review workflow, and
show an append-only event timeline. A CivicAI tracking record does **not**
submit an application to an external government portal or determine official
eligibility. Application tracking does not collect applicant profile fields.
A citizen's response to an information request is visible only to that citizen,
the assigned officer, and admins.

- `POST /api/v1/scheme-applications/` creates a citizen-owned draft using only
  `scheme_id`; `POST /api/v1/scheme-applications/{id}/submit` submits that
  tracking record for CivicAI review.
- `GET /api/v1/scheme-applications/` lists the signed-in citizen's records;
  `offset` and `limit` support pagination.
- `GET /api/v1/scheme-applications/{id}` and
  `GET /api/v1/scheme-applications/{id}/history` are restricted to the owner,
  the assigned officer, or an admin. Citizens see public timeline messages;
  internal officer remarks are withheld.
- `GET /api/v1/scheme-applications/officer/assigned` lists only the signed-in
  officer's assignments. `PATCH /api/v1/scheme-applications/{id}/status`
  advances an assigned record through review and terminal decisions.
- `POST /api/v1/scheme-applications/{id}/additional-information` sends a
  citizen-visible information request. The owner may respond through
  `POST /api/v1/scheme-applications/{id}/additional-information/response`.
- `POST /api/v1/scheme-applications/{id}/assign` assigns an active officer
  (admin only); `GET /api/v1/scheme-applications/admin` and
  `GET /api/v1/scheme-applications/admin/officers` are admin-only monitoring
  endpoints.

Supported statuses are `DRAFT`, `SUBMITTED`, `UNDER_REVIEW`,
`ADDITIONAL_INFORMATION_REQUIRED`, `APPROVED`, and `REJECTED`. Status
transitions are validated server-side. Application notifications use the
existing notification inbox; they contain generic event messages, not
applicant responses or internal remarks. No application content is sent to AI.
Apply `backend/migrations/day17_scheme_application_tracking.sql` after the
existing user, scheme, and notification migrations. `python create_tables.py`
creates the current schema for a new database.

## Scheme application documents

The document module accepts supporting files only for an existing, non-final
scheme application. It stores files in a private local directory outside the
frontend's public assets; API responses never include storage keys or paths.
Citizens can access their own files, officers only files for assigned
applications, and admins can monitor document metadata and activity. Withdrawn
files remain in private storage for audit history and are not downloadable.

Uploads are limited to PDF, PNG, and JPEG files, with extension, declared MIME
type, and file signature checked. The default maximum is 10 MiB and can be
changed up to 50 MiB with `DOCUMENT_MAX_UPLOAD_SIZE_BYTES`. Configure
`DOCUMENT_STORAGE_PATH` to a private, non-public filesystem directory. New
files use random server-generated storage keys; client filenames are not
stored. Deployments should protect the storage volume with their platform's
encryption and backup controls.

Malware scanning is configurable using `DOCUMENT_SCANNER_COMMAND`. For example,
set it to `clamscan --no-summary` when ClamAV is installed. The command receives
a temporary private file path as its final argument; exit code 0 means the
scanner reported clean, 1 means infected, and other outcomes or timeouts are
treated as scan errors. The command is launched without a shell and must run in
a trusted private environment. Operators should use a trusted on-prem scanner;
do not configure an external service without privacy approval. With no scanner
configured, accepted uploads are marked `PENDING_REVIEW` / `NOT_CONFIGURED`;
scan errors are marked `PENDING_REVIEW` / `ERROR`. Neither state means
malware-free. The UI displays this warning. Infected files are rejected and
are not persisted.

- `POST /api/v1/scheme-applications/{application_id}/documents` uploads a
  document using multipart fields `file` and `document_type`; optionally set
  `replaces_document_id` to replace a rejected document.
- `GET /api/v1/scheme-applications/{application_id}/documents` lists authorized
  document metadata; `GET .../{document_id}` retrieves one metadata record.
- `GET .../{document_id}/download` streams the file only after application
  ownership/assignment authorization, as an attachment with `no-store` and
  `nosniff` headers.
- `POST .../{document_id}/withdraw` withdraws an eligible citizen-owned
  document. `POST .../{document_id}/review` lets an assigned officer or admin
  verify or reject an unreviewed document; rejection requires a reason.
- `GET .../{document_id}/history` returns document upload, download, review,
  replacement, and withdrawal events.
- Admin-only `GET /api/v1/scheme-applications/admin/documents`,
  `/admin/documents/statistics`, and `/admin/documents/activity` provide
  paginated metadata, counts, and recent audit events.

Document states are `UPLOADED`, `PENDING_REVIEW`, `VERIFIED`, `REJECTED`, and
`WITHDRAWN`. Only rejected documents may be replaced; verified and withdrawn
documents cannot be changed. Application decisions are terminal for document
uploads and reviews. Apply
`backend/migrations/day18_document_management.sql` after Day 17. New databases
include the document tables through `python create_tables.py`.

## Government service request management

Citizens can create drafts for active service records, submit them for CivicAI
processing, follow an append-only request timeline, respond to information
requests, and upload supporting documents. A CivicAI service request is a
tracking and processing record; it does not submit an application to an
external government system or make an official government decision.

Supported states are `DRAFT`, `SUBMITTED`, `UNDER_REVIEW`,
`ADDITIONAL_INFORMATION_REQUIRED`, `RESUBMITTED`, `IN_PROGRESS`, `COMPLETED`,
and `REJECTED`. Citizens can submit drafts and respond to information requests;
responses move the request to `RESUBMITTED`. Officers can advance only assigned
requests through valid transitions. Completed and rejected requests are
terminal. Public messages and internal officer remarks are stored separately;
citizens never receive internal remarks.

- `POST /api/v1/service-requests/` creates a citizen-owned draft for an active
  service and department. `POST /{request_id}/submit` submits it.
- `GET /api/v1/service-requests/` lists only the signed-in citizen's requests;
  `offset` and `limit` provide pagination. `GET /{request_id}` and
  `GET /{request_id}/history` are restricted to the owner, assigned officer, or
  an administrator.
- `GET /api/v1/service-requests/officer/assigned` lists only the signed-in
  officer's requests. `PATCH /{request_id}/status`,
  `POST /{request_id}/additional-information`, and
  `POST /{request_id}/additional-information/response` implement review and
  information exchange.
- Admin-only `GET /api/v1/service-requests/admin` supports department, officer,
  service, status, and creation-date filters with pagination.
  `POST /{request_id}/assign` assigns or reassigns an active officer from the
  request's department and may set a due date.
- Admin-only `/admin/statistics`, `/admin/officers`, and `/admin/history`
  provide processing counts, eligible assignment options, and audit history.
  Overdue counts include only non-terminal requests with an explicitly assigned
  due date that has passed; requests without due dates are not treated as
  overdue.
- `POST /{request_id}/documents`, `GET /{request_id}/documents`, and
  `GET /{request_id}/documents/{document_id}/download` provide request-scoped
  private supporting-document access. Uploads use the same PDF/PNG/JPEG,
  signature, size, private-storage, and configurable scanner controls as scheme
  application documents. A missing scanner is reported as
  `NOT_CONFIGURED`, not as a clean scan.

Request notifications use the existing inbox and event-key deduplication.
Document metadata and timelines never include storage paths or client
filenames. Citizens can access only their requests and files; officers can
access only requests assigned to them in their department; admin controls
require the admin role. Apply
`backend/migrations/day19_service_request_management.sql` after Day 18. New
databases include the request, history, document, and notification subject
tables through `python create_tables.py`.

## Gemini service

Set `GEMINI_API_KEY` only in the ignored `backend/.env` or the deployment
secret manager. `GEMINI_MODEL` defaults to `gemini-4-neon`; configure
`GEMINI_TIMEOUT_SECONDS` from 1 to 120 seconds as needed. Category-to-department
recommendations can be configured with the JSON
`AI_CATEGORY_DEPARTMENT_MAPPING` setting in `.env`; every supported category
must map to a non-empty department. The key is loaded as a secret and is never
returned by API responses or application logs.

- `GET /api/v1/ai/status` reports configuration and model name without making a network request.
- `POST /api/v1/ai/test` is admin-only and sends one fixed, non-sensitive sample prompt to Gemini.
- `POST /api/v1/ai/classify-complaint` requires authentication and accepts only a synthetic example with `is_synthetic: true`. It returns a controlled category, a department from the configured mapping, priority, summary, recommendation, confidence, and processing status.
- `POST /api/v1/ai/assistant` requires authentication and answers questions using active scheme/service records and fixed CivicAI service guidance. It returns citations to the matching approved sources.

Gemini requests use `store=false`, bounded output, and a configured timeout.
The complaint-classification endpoint rejects requests without an explicit
synthetic-data assertion and screens common contact details, names, street
addresses, and tracking numbers before sending text. Do not enter real
complaints or identifying information; these checks cannot prove that arbitrary
text is synthetic. Classification results are advisory, priorities must be
supported by the example, and the backend derives department/action
recommendations from controlled mappings. Transient 429/5xx failures receive
one retry; malformed model output produces a marked safe fallback. Tests mock
Gemini responses and do not make real API calls. Any future processing of real
citizen content requires explicit consent and additional data-minimization
controls.

## Citizen assistant

The assistant retrieves only active scheme and service records linked to active
departments, plus a fixed set of CivicAI service instructions. It does not
retrieve complaint records, account profiles, conversation history, or
application state. User questions are used locally for retrieval and are not
sent to Gemini. Catalog excerpts are screened for common names, contact
details, addresses, and tracking numbers before they can reach Gemini. This
pattern-based screening cannot detect every possible sensitive detail. User
questions are not persisted by the application, and application logs do not
include question text.

Gemini receives only a bounded set of retrieved public sources. Its response
must be valid JSON, cite source IDs from that set, and reproduce a verbatim
excerpt from the cited source. Invalid output, unsupported source references,
provider errors, or claims of guaranteed eligibility/submission produce an
extractive response from approved sources. The response is guidance, not an
eligibility decision or proof that an application was filed. Complaint tracking
must be done through the signed-in citizen's My Complaints view; tracking
numbers must not be entered into the assistant.

The endpoint applies a per-user in-memory limit of 20 requests per minute per
backend process. Deployments with multiple workers or replicas should enforce
the same limit at a shared gateway or distributed rate limiter.

## Officer complaint workflow

Admins and department-assigned officers can manage complaint assignment,
status transitions, remarks, and resolution notes. Officers may access only
complaints in their department or unassigned records available for assignment;
admins may manage all departments.

- `GET /api/v1/complaints/managed` lists officer/admin workflow complaints.
- `PATCH /api/v1/complaints/{id}/assignment` assigns a department and optional
  department officer.
- `PATCH /api/v1/complaints/{id}/status` validates the status transition and
  records remarks, resolution notes, and audit actions.
- `GET /api/v1/complaints/{id}/actions` returns the officer action history.

Resolved or closed complaints require a resolution note. Closing, reopening,
and unsupported status jumps are rejected. Assignment and status updates retain
citizen notification behavior.

Apply `backend/migrations/day13_officer_workflow.sql` once to an existing
PostgreSQL database before deployment. New databases include department
membership, resolution notes, and complaint actions through
`python create_tables.py`.

## Administrative analytics

Complaint totals, status breakdown, department/category/priority counts,
resolution rate, and daily or monthly trends are available only to
database-backed `officer` and `admin` accounts.

- `GET /api/v1/analytics/overview` returns anonymized, aggregated complaint
  statistics.
- Supported filters are `date_from`, `date_to`, `status`, `category`,
  `priority`, `department_id`, and `granularity=daily|monthly`.
- Responses contain only aggregate labels and counts, trend periods, resolution
  metrics, and deterministic administrative insights. They do not include
  complaint titles, descriptions, tracking numbers, user identities, or
  document data.

### Government intelligence

The cross-module government intelligence API and dashboard are administrator-only:

- `GET /api/v1/admin/intelligence/overview`
- `GET /api/v1/admin/intelligence/complaints`
- `GET /api/v1/admin/intelligence/schemes`
- `GET /api/v1/admin/intelligence/service-requests`
- `GET /api/v1/admin/intelligence/departments`
- `GET /api/v1/admin/intelligence/trends`
- `GET /api/v1/admin/intelligence/ai-insights`
- `GET /api/v1/admin/intelligence/reports` exports aggregate CSV data.

All endpoints accept inclusive UTC `date_from` and `date_to` dates, an optional
`department_id`, and an optional exact `status`. Complaints are filtered by
`created_at`; submitted scheme applications and service requests are filtered
by `submitted_at`. Complaint department metrics use the assigned department or,
when absent, the recommended department. Scheme application department metrics
use the assigned officer's department; service requests use their stored
department. Daily trends require both dates and span at most 366 days; monthly
date ranges are limited to five years. Department and officer summary lists
support `limit` and `offset`.

Metric definitions:

- Complaint totals include every matching complaint. Pending workload includes
  `pending` and `under_review`; `in_progress` is reported separately.
- Scheme totals include submitted applications only; `SUBMITTED`,
  `UNDER_REVIEW`, and `ADDITIONAL_INFORMATION_REQUIRED` count as pending.
  Eligibility is not treated as an approval.
- Service request totals include submitted requests only; active statuses count
  as pending. Overdue means a non-terminal submitted request has an explicitly
  assigned `due_at` earlier than the current UTC time. Missing due dates are
  not overdue.
- Processing time uses only completed service requests with a submitted time
  and a recorded completion history event later than submission. Department
  completion rate is completed submitted requests divided by all matching
  submitted requests for that department.
- Department total workload is the sum of assigned complaints, submitted
  applications, and submitted service requests. Department trend rows group
  requests by submission period and show how many in each cohort are currently
  completed.
- AI insights send Gemini only allowlisted aggregate topics, fact identifiers,
  and numeric metrics. Groups smaller than three are excluded from AI
  candidates. Gemini only ranks existing facts; CivicAI renders their
  deterministic, source-backed wording. Invalid or unavailable model output
  uses a deterministic fallback. Citizen data, record identifiers, free text,
  and document contents are never sent. These insights are advisory and make
  no official decisions.

These endpoints add no database tables or migration; the existing complaint
analytics endpoint remains available to officers and administrators.

## Complaint notifications and status history

Complaint submission and officer/admin status changes create in-app
notifications for the owning citizen. Notification events use a unique
`event_key` to prevent duplicates. Citizens can list their own notifications,
read the unread count, and mark individual notifications as read.

- `GET /api/v1/notifications/` lists the signed-in citizen's notifications.
- `GET /api/v1/notifications/unread-count` returns the unread count.
- `PATCH /api/v1/notifications/{notification_id}/read` marks an owned notification as read.
- `GET /api/v1/complaints/{id}/history` provides the existing chronological status timeline.
- Existing tracking endpoints remain the citizen-facing way to locate authorized complaints.

Apply `backend/migrations/day12_notifications.sql` once to an existing PostgreSQL
database before deployment. New databases include the notification table through
`python create_tables.py`.

## 21-day milestone summary

| Day | Milestone |
|---|---|
| 1 | Initial CivicAI project setup. |
| 2 | FastAPI architecture, settings, CORS, and health APIs. |
| 3 | PostgreSQL integration, SQLAlchemy sessions, and core models. |
| 4 | Registration, Argon2 password hashing, JWT authentication, and roles. |
| 5 | Complaint submission, tracking, recommendations, and status history. |
| 6 | Government scheme catalog and admin management. |
| 7 | Backend integration testing and review. |
| 8 | Gemini service integration. |
| 9 | No separate Day 9 milestone commit is recorded in the repository history. |
| 10 | AI complaint intelligence for explicitly synthetic examples. |
| 11 | Complaint analytics dashboard. |
| 12 | Citizen notifications and status timelines. |
| 13 | Officer complaint workflow and audit actions. |
| 14 | Non-binding scheme eligibility assessment and scheme history. |
| 15 | Grounded citizen assistant over approved scheme and service information. |
| 16 | Government service directory. |
| 17 | Scheme application tracking and officer review. |
| 18 | Private scheme application document management. |
| 19 | Government service request workflow and supporting documents. |
| 20 | Admin government intelligence and aggregate-only AI priorities. |
| 21 | Integration checks, PostgreSQL 16 verification, security fixes, Docker configuration, and deployment documentation. |

## Local development and testing

For backend development, create `backend/.env` from
`backend/.env.example`, configure a PostgreSQL `DATABASE_URL`, and set a unique
`JWT_SECRET_KEY`. Start the API from `backend/`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --log-level info
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Run backend tests and Python compilation from `backend/`, and frontend checks
from `frontend/`:

```powershell
python -m unittest discover -s tests
python -m compileall -q app tests
npm run lint
npm run build
```

The default test suite uses isolated in-memory SQLite databases. Run PostgreSQL
integration validation separately against a **disposable PostgreSQL 16
database**; do not treat SQLite as a substitute for PostgreSQL migration or
dialect validation.

## Docker Compose deployment

The local Compose stack provides PostgreSQL 16, the FastAPI backend, and the
React static frontend. The backend and database have no published host ports.
The frontend port is bound to loopback by default; terminate HTTPS at a trusted
same-host reverse proxy before exposing the service to users.

1. Copy the root `.env.example` to `.env`.
2. Replace `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` with unique values. Generate
   a URL-safe JWT secret with
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
3. Set `FRONTEND_ORIGIN` to the browser-visible origin. For a deployed site use
   its `https://` origin; the default `http://localhost:8080` is for local use
   behind loopback only. Keep the root `.env` out of Git.
4. Validate and start the images:

```powershell
docker compose config -q
docker compose up --build -d
docker compose ps
```

For a **new empty database**, initialize the current model schema once:

```powershell
docker compose exec backend python create_tables.py
```

For an existing database, take and verify a backup first, then apply the
versioned scripts in this order. They are SQL migrations, not an automatic
startup task; deployment must not silently mutate the database on API startup.

```text
day5_grievances.sql
day6_schemes.sql
day12_notifications.sql
day13_officer_workflow.sql
day14_scheme_eligibility.sql
day16_service_directory.sql
day17_scheme_application_tracking.sql
day18_document_management.sql
day19_service_request_management.sql
```

The current scripts were applied twice in order to a disposable PostgreSQL 16
database. For the default Compose database credentials, PowerShell can stream
each script to `psql` as follows:

```powershell
$migrations = @(
  "day5_grievances.sql", "day6_schemes.sql", "day12_notifications.sql",
  "day13_officer_workflow.sql", "day14_scheme_eligibility.sql",
  "day16_service_directory.sql", "day17_scheme_application_tracking.sql",
  "day18_document_management.sql", "day19_service_request_management.sql"
)
foreach ($migration in $migrations) {
  Get-Content ".\backend\migrations\$migration" -Raw |
    docker compose exec -T db psql -v ON_ERROR_STOP=1 -U civicai -d civicai -f -
  if ($LASTEXITCODE -ne 0) { throw "Migration failed: $migration" }
}
```

Change the `psql` username/database if those Compose values were customized.
Do not run `create_tables.py` as a substitute for upgrading an existing schema.

### Production configuration and operations

- **HTTPS:** Compose intentionally binds `HTTP_PORT` to `127.0.0.1`. Configure a
  same-host TLS reverse proxy for the public HTTPS domain, prevent direct
  external access to the loopback HTTP listener, set `FRONTEND_ORIGIN` to the
  exact HTTPS origin, and enable HSTS at the TLS edge. HTTPS termination and a
  production reverse proxy are not included in this repository.
- **Secrets:** `.env.example` files contain placeholders only. Use a secret
  manager for production, rotate credentials if exposed, and never commit
  `.env`, database dumps, or private documents.
- **Database and files:** Compose persists PostgreSQL in `postgres_data` and
  uploads in the separate private `private_documents` volume. Back up and
  restore both datasets together using encrypted off-host storage, and test
  restoration regularly. Restrict backup access because document files may
  contain sensitive citizen information.
- **Scanner:** `DOCUMENT_SCANNER_COMMAND` is empty by default. In that state
  uploaded documents remain marked as pending security review; they are not
  described as malware-free. Install a trusted scanner in the backend runtime,
  configure the command and timeout, and verify scanner failure behavior before
  production use. ClamAV command behavior is documented in the document
  management section.
- **Uploads:** `DOCUMENT_MAX_UPLOAD_SIZE_BYTES` supports 1 KiB through 50 MiB.
  The Nginx upload ceiling is 50 MiB. Keep storage private and monitor volume
  capacity.
- **Logs and monitoring:** Uvicorn logs to container stdout/stderr. Compose
  configures Docker JSON logs with size and file-count rotation. Monitor
  container health, database availability, disk/volume capacity, and scanner
  failures; avoid logging request bodies or document content.
- **Configuration:** root `.env.example` documents Compose settings;
  `backend/.env.example` documents local API settings, including database URL,
  JWT, Gemini, CORS origin, document storage, scanner, and log level.
  Compose keeps the document volume at `/data/private_documents`; direct local
  backend runs may set `DOCUMENT_STORAGE_PATH` in `backend/.env`.
- **API documentation:** `/docs` and `/redoc` are available on the backend
  service for development. The Compose frontend proxy only forwards `/api/`
  paths; do not publish the backend port or expose interactive API docs
  publicly without a separate access-control decision.

Useful local operations:

```powershell
docker compose logs -f backend
docker compose exec db pg_isready -U civicai -d civicai
docker compose down
```

`docker compose down` preserves named volumes. Do not use `docker compose down
-v` unless intentionally deleting the database and private uploaded files.

### Backup and restore

Back up the database and private document volume together during a maintenance
window, and store the resulting files encrypted outside the repository. The
following PowerShell example uses the Compose service's container and a
pre-created `D:\secure-backups` directory:

```powershell
$dbContainer = docker compose ps -q db
docker compose exec db pg_dump -Fc -U civicai -d civicai -f /tmp/civicai.dump
docker cp "$($dbContainer):/tmp/civicai.dump" D:\secure-backups\civicai.dump
docker compose exec db rm -f /tmp/civicai.dump

$backendContainer = docker compose ps -q backend
docker run --rm --volumes-from $backendContainer `
  -v "D:\secure-backups:/backup" alpine `
  tar -czf /backup/private-documents.tar.gz -C /data/private_documents .
```

For restore, stop API writes, copy the dump into the database container and
restore it, then restore the document archive into the same private volume.
`pg_restore --clean --if-exists` replaces database objects, so verify the
target database and backup before running it:

```powershell
$dbContainer = docker compose ps -q db
docker cp D:\secure-backups\civicai.dump "$($dbContainer):/tmp/civicai.dump"
docker compose exec db pg_restore -U civicai -d civicai --clean --if-exists /tmp/civicai.dump
docker compose exec db rm -f /tmp/civicai.dump

$backendContainer = docker compose ps -q backend
docker run --rm --volumes-from $backendContainer `
  -v "D:\secure-backups:/backup" alpine `
  tar -xzf /backup/private-documents.tar.gz -C /data/private_documents
```

Use the configured PostgreSQL username/database if they differ from Compose
defaults. Regularly test recovery from both backups; neither backup procedure
nor a production disaster-recovery exercise has been executed by this project.

## Security audit and limitations

The Day 21 static security review found and prompted fixes for cross-department
access to unassigned complaints and public exposure of the plaintext Compose
port. The complaint access check now uses the assigned department or, for an
unassigned complaint, its recommended department. The frontend port now binds
to loopback and the deployment instructions require external TLS termination.
The review was static and does not replace penetration testing, production
configuration review, threat modeling, or operational monitoring.

Additional limitations:

- The application has not been deployed to a public or production environment.
- TLS termination, secret management, distributed rate limiting, and a
  malware scanner must be configured by the operator.
- The citizen assistant uses bounded approved records and safe fallbacks, but
  pattern-based PII screening cannot guarantee that arbitrary text is
  non-sensitive.
- The in-memory assistant rate limit is per backend process; use a shared
  gateway or distributed limiter for multiple workers/replicas.
- Scheme eligibility assessments and all AI insights are advisory; CivicAI
  does not integrate with external government submission systems or make
  official decisions.
- SQLite automated tests do not cover every PostgreSQL concurrency or
  deployment condition. PostgreSQL integration results must be reported
  separately.
