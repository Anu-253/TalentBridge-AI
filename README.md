**Atlas edition** — Follow START-HERE.md for launch instructions. The older demo instructions below apply only to QA.

# TalentBridge AI | Connected local build

Extract the whole archive into a fresh directory. Run one server at a time. Use a Windows PC with Python 3.13 or 3.12 and internet for the first installation. The frontend is compiled into backend/web. No npm step is needed to run it.

## Atlas

Run Start-Atlas.cmd from the extracted project. It creates a local virtual environment and installs dependencies. It offers to reuse only the URI from %USERPROFILE%/TalentBridge-AI/backend/.env. If unavailable, enter the full connection URI in the hidden terminal prompt. Never share the URI, passwords, JWT, or .env. Use a development cluster with access for this computer and a database user with read/write permission on the intended development database.

Press Enter to choose talentbridge_dev or enter your existing development database name to use its records. A fresh backend/.env is created once. It is never overwritten. To correct bad settings, edit that copy locally. The read-only check verifies connectivity and index compatibility. Check the printed database name before confirming startup. Startup creates indexes. If a check fails, stop and review the message. Only share redacted errors.

Open http://127.0.0.1:8000/portal/ after startup. Create accounts through the role buttons. Use separate browser profiles for candidate and recruiter. Create a job through Manage jobs. Candidates can edit location and upload a sample DOCX under Profile & résumé. Apply from the job card. Refresh the recruiter dashboard to review, compare and shortlist. Refresh Applications to check the candidate status. Restart the server and sign in again to verify persistence. Ctrl+C stops the server.

New Atlas databases start empty. The dashboard uses the signed-in account. Landing examples are illustrations. Résumé binaries stay in backend/uploads on this computer. MongoDB stores metadata and parsed results. Keep the uploads directory when moving servers. Do not publish this local build or use personal résumés for testing.

## Temporary demo

Start-Demo.cmd launches the original in-memory database with sample records. Data resets when stopped. Register test accounts or sign in as demo.candidate@example.com or demo.recruiter@example.com with Demo@12345. These accounts are only seeded in demo mode.

## Development

Use Node 24 and run npm ci then npm run build inside frontend after source edits. The Vite entry points are index.html (landing/auth), dashboard.html (role-aware React dashboard) and workspace.html (existing React feature pages). FastAPI serves them together under /portal/. Use the backend launcher above for normal use. The local ML provider runs inside the FastAPI process. See ML-SETUP.md for the current defaults. See backend/docs/AI_CONTRACT.md. Status values are applied (Submitted), reviewing (In review), shortlisted and rejected. Applicant location is captured when applying. The dashboard's comparison is for the current filtered list. Jobs provides detailed reports.

Run python -m pytest tests -q in backend with the virtual environment active. The optional qa/browser_demo.py requires a fresh demo on port 8000 and Playwright Chromium. Do not run the browser test against Atlas. Earlier standalone documentation in backend is historical.
