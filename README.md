# TalentBridge AI

[![TalentBridge CI](https://github.com/Anu-253/TalentBridge-AI/actions/workflows/talentbridge-ci.yml/badge.svg?branch=main)](https://github.com/Anu-253/TalentBridge-AI/actions/workflows/talentbridge-ci.yml)

TalentBridge helps candidates understand which skills they need for a job and follow their application after they submit it. Recruiters can define requirements, compare applicants and communicate decisions through the same platform.

For example, a Data Analyst opening might require Python and SQL and list AWS as a preference. A candidate who knows Python and SQL can see that AWS is optional before deciding to apply. The recruiter makes the hiring decision.

[Quick start](#quick-start-on-windows) · [Architecture](#architecture) · [Job matching](#job-matching) · [Testing](#testing-and-continuous-integration)

## What users can do

| Candidate portal | Recruiter portal |
| --- | --- |
| Upload a text-based PDF or DOCX résumé and review extracted skills | Post openings with required and preferred skills |
| Filter and save jobs, check fit and explore skill gaps | Compare applicants and inspect match reports |
| Simulate how a new skill could affect a match | Review project evidence that candidates choose to share |
| Track completed stages, read alerts and message recruiters | Update application status and respond to candidates |

**Skill Evidence Passport** scans a public GitHub repository for evidence such as imports and dependencies. **Project Defense** gives candidates five practice questions about their work. Candidates can share a summary while keeping their answers private. The practice report counts discussion cues. It cannot establish authorship or technical correctness.

**Pip** accepts typed or spoken questions. Candidates can ask “Which skills am I missing?” Recruiters can ask “Which applications need a first review?” The backend limits available tools according to the signed-in user's role.

## Quick start on Windows

Install Git, Python 3.12 with the Windows Python launcher and Docker Desktop with Docker Compose v2. Start Docker Desktop. The repository includes compiled portal files, so you can run the app without installing Node.js.

### 1. Get the project

```powershell
git clone https://github.com/Anu-253/TalentBridge-AI.git
Set-Location TalentBridge-AI
```

### 2. Configure MongoDB Atlas and email

Use a development database. Allow your current IP in Atlas and create a database user who can read, write and create indexes on that database.

For a fresh installation, run the setup helper from the repository root.

```powershell
.\Setup-Gmail.cmd
```

The helper starts Atlas setup if needed. Enter the connection URI privately, confirm the database name and configure a Gmail sender with an app password. New registrations require email verification. See [Gmail setup](GMAIL-SETUP.md) for instructions.

If you already have a working installation, preserve the existing `backend/.env` and signing key. Keep credentials, verification codes and uploaded résumés out of Git. [The example file](backend/.env.example) lists the configuration fields.

### 3. Enable local generation for Pip (optional)

Install Ollama on the host laptop, start it and download the configured model.

```powershell
ollama pull qwen2.5:3b
ollama list
```

The local Compose configuration enables Pip's local model by default. To disable generation for this PowerShell session, run `$env:TB_PIP_LOCAL = "false"` before launching. Supported queries can still use direct or guided replies.

### 4. Launch and verify

```powershell
.\Start-Atlas.cmd
```

The launcher builds the container, waits for it to become healthy and checks the Atlas connection before opening the [portal](http://localhost:8127/portal/). The [health endpoint](http://localhost:8127/health) should report the following values.

```json
{"status":"ok","database":"connected","environment":"atlas"}
```

To stop the app, run `docker compose down`. Keep the named volume if you need the uploaded résumés.

## Architecture

```mermaid
flowchart TD
    C[Candidate portal] --> API[FastAPI]
    R[Recruiter portal] --> API
    API --> V[Token, role and input checks]
    V --> DB[(MongoDB Atlas)]
    V --> M[Python matching engine]
    V --> P[Pip assistant]
    P --> T[Permitted account tools]
    T --> DB
    P --> O[Ollama on the host]
```

React and Vite power the portals. FastAPI serves the compiled pages and handles API requests. Pydantic validates request data, and PyMongo connects the backend to Atlas. The application checks permissions on the server.

**Example application flow**

1. A candidate submits an application. The API checks identity, job availability and duplicate submissions.
2. A valid submission returns `201 Created`. A repeat submission returns `409 Conflict`.
3. An authorized recruiter updates the status. A candidate attempting the same operation receives `403 Forbidden`.
4. The candidate can review the update in the tracker. Only recorded stages appear as completed.

### Demo environment

Docker maps `127.0.0.1:8127` on the laptop to port `8000` in the container. Atlas stores application records in the cloud. A Docker volume holds uploaded résumé files. Ollama runs on the host at port `11434`.

For a remote demo, an access-controlled ngrok HTTPS tunnel can forward traffic to the portal on port 8127. Keep the laptop awake, Docker running and the tunnel connected. Verify access restrictions before sharing the link. Keep Ollama private. GitHub Actions runs checks in the cloud and does not host the live portal.

## Job matching

The parser normalizes skill names using a vocabulary and aliases. Explicit recruiter selections take priority over inferred requirements. Scanned image résumés need separate OCR processing.

| Base score component | Default weight |
| --- | ---: |
| Required skill coverage | 70% |
| Preferred skill coverage | 15% |
| Experience | 15% |

When a skill group is absent, the engine rescales the remaining weights. It then combines 90% of the rounded base score with 10% TF-IDF cosine similarity over job-relevant skills. Without skill terms, the base score stands alone.

A [regression test](backend/tests/test_ml_core.py) checks that a candidate with Python and SQL scores 84/100 when AWS is optional in the test job. The score describes compatibility with stated requirements. It does not predict hiring probability.

## Pip and model evaluation

Pip uses a cached LinearSVC classifier with character-level TF-IDF features for eight intents. It can abstain when the top two decision scores differ by less than 0.32. The local generation path uses Qwen2.5 3B through Ollama, role-specific prompts and a structured response format.

In a leave-one-out check on 49 authored questions, the [classifier](backend/app/services/pip_intent.py) returned 22 correct labels, 6 incorrect labels and 21 abstentions. That is 44.9% correct across all examples and 78.6% correct among the 28 classified questions. This small evaluation covers intent classification only. End-to-end response quality still needs independent user testing.

## Testing and continuous integration

Run the backend suite from the repository root. Use an isolated environment and leave real test database settings unset.

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..
```

To rebuild the frontend after editing its source, install Node.js 24 and run the following commands.

```powershell
Set-Location frontend
npm ci
npm run build
Set-Location ..
docker compose up --build -d
```

The [GitHub Actions workflow](.github/workflows/talentbridge-ci.yml) runs on pushes to main and ci/** branches, pull requests targeting main and manual dispatch. It runs Pytest against an isolated database, saves a JUnit report, verifies three portal pages and builds the Docker image without publishing it.

[Recorded main-branch run](https://github.com/Anu-253/TalentBridge-AI/actions/runs/52537445527) — 141 tests passed with 4,476 warnings. The frontend and Docker builds passed. Review warnings separately. Check live Atlas connectivity, email delivery and Ollama replies before a demonstration.

## Repository guide

| Path | Purpose |
| --- | --- |
| [frontend/](frontend/) | React source and Vite build |
| [backend/app/routes/](backend/app/routes/) | API endpoints and permissions |
| [backend/app/services/](backend/app/services/) | Matching, résumé processing and intent classification |
| [backend/web/](backend/web/) | Compiled portal assets |
| [backend/tests/](backend/tests/) | Automated tests |
| [qa/](qa/) | Browser scenarios and recorded checks |
| [compose.yaml](compose.yaml) | Local Docker configuration |

## Troubleshooting

- **Portal fails to start.** Check Docker Desktop, port 8127 and Atlas network access. Run `docker compose logs --tail 30 portal` locally and redact sensitive values before sharing logs.
- **Verification email does not arrive.** Review the sender settings in [Gmail setup](GMAIL-SETUP.md) and check the recipient’s spam folder.
- **Pip uses guided replies.** Confirm Ollama is running and `ollama list` includes `qwen2.5:3b`. Check the Compose setting for local inference.
- **Only one role appears on the recruiter dashboard.** Clear location and experience filters, then use the opening selector to switch roles.

## Team

Anagha P Kulkarni, Nisha Shankar, Chinmaya and Chaithali C B
