# TalentBridge AI | Member 4 handoff

Start with docs/AI_CONTRACT.md and docs/sample_requests.json. The P0 backend sends extracted resume text and structured candidate and job profiles. No database, credentials, frontend or running backend is required here.

## Run on Windows with Python 3.12
Open PowerShell in this extracted folder.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe check.py
& .\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8001
```

Open http://127.0.0.1:8001/docs and try each POST using the corresponding JSON object in docs/sample_requests.json. Stop with Ctrl+C. The supplied service uses keyword matching. All examples are synthetic. The check runs the backend HTTP adapter against the service in memory and validates response shapes. Model quality requires separate evaluation.

## What to build

1. Implement the five methods in app/services/ai/base.py in a new class. In server.py replace the service assignment with your class instance. Keep the JSON names and models in app/services/ai/types.py. Set provider to identify your implementation.
2. Start with text parsing and skill normalization, then matching, gap explanations, readiness and simulation. Reuse skills.py and skill_vocab.py where helpful. The backend already handles PDF and DOCX extraction via resume_files.py.
3. See docs/SCORING.md for the provisional baseline. Agree on any change to the formula and use of TF-IDF and cosine similarity with the backend owner. Keep explanations tied to supplied evidence and suggest only truthful edits. Recruiters make decisions.
4. Run check.py again. Test missing inputs, empty lists and score consistency. Return your source, requirements, test results and scoring notes via your feature branch. Exclude .env, .venv and real resumes.

For local integration the backend owner runs the regular backend with AI_PROVIDER=http and AI_SERVICE_URL=http://127.0.0.1:8001 on the same machine as this service. The P0 demo.py explicitly uses the mock. Port 8000 belongs to the backend. This standalone starter has no authentication and is intended for local development only.
