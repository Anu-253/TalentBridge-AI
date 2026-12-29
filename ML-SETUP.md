# TalentBridge Connected ML

This release adapts member4-ai-ml at 709cf6821807630f2c18ea05dc5baa6064fd73a7 to run inside the existing backend. This edition includes the updated application review and resume reporting UI. No standalone public ML server or port 8001 is needed.

## Windows

1. Stop the old server with Ctrl+C. Extract this ZIP into a new folder. Keep the old folder.
2. For offline sample data after installation run Start-Demo.cmd. To use your existing development database instead, copy the old backend/.env into this new backend folder locally. Copy the old backend/uploads folder too if you want existing resume downloads to work. Never share either. Keep the old uploads as a backup.
3. Run Start-Atlas.cmd for Atlas. The launcher installs packages into its own virtual environment and uses AI_PROVIDER=ml for the process even if your old file says mock. Check the selected database before confirming startup. Startup initializes indexes. No database migration or seed is required. When running uvicorn directly, set AI_PROVIDER=ml in the environment first.
4. Open http://127.0.0.1:8000/portal/ and http://127.0.0.1:8000/ai/status. Expect tfidf-sklearn and mlConnected true. Check /health separately for database connectivity. Existing records are not bulk reprocessed. New uploads use the local parser.
5. From backend, run .\.venv\Scripts\python.exe -m pytest -q for local tests. Leave TEST_MONGODB_URI and TB_ALLOW_REAL_TEST_DB unset. The original regression suite explicitly selects mock. Additional ML tests cover real local scoring and API calls using mongomock. The browser scenario uses demo data only.

## Matching

Skills come from a fixed dictionary and aliases. Explicit recruiter fields take precedence. Free text parsing uses heading and phrase rules. Review inferred skills, especially mixed or ambiguous clauses. PDF text and DOCX are supported. Scanned images need OCR outside this release.

The base score uses required skills, preferred skills and experience with default weights 70/15/15, renormalized for absent skill groups. Final score is 90% of the rounded base plus 10% TF-IDF cosine similarity on distinct canonical job skills and the candidate's subset. Only job-relevant skills count. With no skill terms, only the base is used. Readiness averages the best five jobs unless a target is specified. These are experimental heuristics, not a trained predictor of hiring outcomes. Human review is required.

## Optional endpoints in /docs

- Recruiter POST /jobs/tools/extract-skills accepts a JSON description field and suggests required and preferred lists.
- Candidate POST /candidates/me/match-description accepts the same field and uses the authenticated candidate's profile.
- Candidate POST /candidates/me/career-advice/{job_id}?consent=true uses an open job. To enable, set GROQ_ENABLED=true and GROQ_API_KEY locally in backend/.env, then restart Atlas mode. GROQ_MODEL defaults to openai/gpt-oss-120b. Verify account access before use. The demo disables outbound advice. This API sends only the score and recognized skill names to Groq, no raw resume, identity or free text. Use only with permission. No UI controls added.

The original P0 constraints, scoring documents and remote HTTP contract are historical references. Use this guide for this release. Live Groq and Atlas were not tested for this package.
