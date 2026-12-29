# TalentBridge AI - Backend

FastAPI + MongoDB Atlas (PyMongo) + JWT. Candidate and recruiter portals, jobs, applications, saved jobs, resumes,
dashboards, and an AI/ML integration layer (local ML by default, see ../ML-SETUP.md).

## Quick start (from `backend/`)
```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # then edit .env (never commit it)
#   MONGODB_URI  - Atlas > Connect > Drivers (allow your IP under Network Access)
#   MONGODB_DB   - required database name
#   JWT_SECRET   - python -c "import secrets; print(secrets.token_urlsafe(48))"
uvicorn app.main:app --reload --port 8000
```
Open **http://localhost:8000/docs** (Swagger; use *Authorize* with a registered email + password). Health: `/health`.
Startup fails fast with a clear message if `JWT_SECRET` is missing or MongoDB is unreachable. Indexes are created on startup.

Optional demo data (the same sample jobs/candidates the two frontends hardcode; writes to YOUR database):
```bash
python -m app.scripts.seed --confirm     # accounts: demo.recruiter@example.com, demo.candidate@example.com; password Demo@12345 (set SEED_PASSWORD to change). DEMO ONLY.
```

## Tests
```bash
pip install -r requirements-dev.txt
pytest -q                                            # in-memory Mongo (mongomock), no credentials needed
TB_ALLOW_REAL_TEST_DB=yes TEST_MONGODB_URI=mongodb://127.0.0.1:27017 pytest -q # same suite against a real MongoDB (uses a throwaway DB, dropped afterwards)
python scripts/smoke_test.py http://127.0.0.1:8000   # live end-to-end check of a running server (40 steps)
```
Postman: import `postman/TalentBridge-AI.postman_collection.json` (set `baseUrl`; run top to bottom - it saves tokens/ids).

## Layout
```
app/main.py            uvicorn entry (app = create_app())      app/factory.py   app factory, CORS, error handlers
app/config/            settings.py (env) , database.py (client, collections, indexes)
app/auth/              security.py (bcrypt, JWT) , dependencies.py (current user, role guards)
app/models/            enums
app/schemas/           pydantic request/response models (canonical Job schema in job.py)
app/routes/            auth candidates recruiters jobs applications saved_jobs resumes simulator system
app/services/          scoring, skills, matching, jobs, applicants, dashboards, resume_files, ai/ (interface, mock, http, types)
app/scripts/seed.py    demo data       scripts/smoke_test.py   live e2e check       tests/   pytest suite
docs/                  API.md  SCORING.md  AI_CONTRACT.md  FRONTEND_INTEGRATION.md
```
Collections: `users, candidates, recruiters, jobs, applications, resumes, match_results, skill_reports, saved_jobs`
(unique: `users.email`, `applications(candidateId,jobId)`, `saved_jobs(candidateId,jobId)`, `match_results(candidateId,jobId)`, one profile per user).
Documents use the same camelCase field names as the API; ids are ObjectIds in the DB and 24-char strings in the API.

## Docs
[API reference + real sample responses](docs/API.md) - [Scoring](docs/SCORING.md) - [AI contract](docs/AI_CONTRACT.md) - [Frontend integration](docs/FRONTEND_INTEGRATION.md)

## Known limitations
* Uploaded resume files are stored on local disk (`UPLOAD_DIR`); use object storage if deploying to an ephemeral host.
* No password reset, email verification, refresh tokens or rate limiting (not in the project requirements).
* Scanned/image-only PDFs are rejected (no OCR). `.doc` is unsupported.
* Dashboard/job-list matching calls the AI service once per open job (capped); add a batch endpoint when the real module exists.
