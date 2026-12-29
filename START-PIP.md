**Atlas edition** — Follow START-HERE.md for launch instructions. The older demo instructions below apply only to QA.

# Pip • Local assistant pilot

Stop the old backend with Ctrl+C. Extract the ZIP into a new folder.

1. Install Ollama for Windows from https://ollama.com/download/windows and start it.
2. Run ollama pull qwen2.5:3b in PowerShell. The initial model download and Python setup need internet.
3. Double-click Start-Pip.cmd for the temporary demo and bundled frontend. Register a fictional account and open Ask Pip.
4. Ask “How do I prepare for a SQL interview?”. Local AI in the footer means the model answered. If unavailable, check ollama list for qwen2.5:3b and make sure Ollama is running. Simple greetings and some common questions use instant replies. Model calls share an 18-second budget before fallback. Start-Demo.cmd runs basic mode by default.
5. Candidate test: add Python and SQL in Profile. Ask “Find Python openings and tell me which skills to learn first.” Recruiter test: create a job, then ask “Which openings need a first review? Summarize my pipeline too.”

After installation, the demo can run offline. Demo records reset on shutdown. For Atlas see START-HERE.md. Set PIP_LOCAL=true in the new backend/.env after Atlas configuration, leave AGENT_PLANNER and GROQ_ENABLED false and restart Start-Atlas.cmd. Atlas requires internet.

The backend retrieves up to three relevant snippets from a short guide and the latest 50 accessible job descriptions using TF-IDF. Pip receives the question and up to three prior exchanges. The local model can answer directly or request up to two distinct role-checked lookups before replying. Expand Retrieved context to inspect retrieval. Tools are read-only. Verify facts before acting.

The model runs at http://127.0.0.1:11434. Chat and tool results may include personal information. Use fictional records. Session storage retains recent messages until sign out or clearing chat. Backend tests use simulated model responses and the browser test covers basic mode. Check real inference, privacy, authentication and rate limits before public release.

## Studio update
Start-Pip.cmd checks for the Ollama command and offers to download the model when missing. The chat footer reports the most recent chat mode even while monitoring. A local TF-IDF and linear SVM intent classifier trained on small authored examples supplements rule handling for basic questions. This classifier recognizes intents, not employability. Matching uses TF-IDF similarity and weighted criteria, not a validated hiring predictor. A local Ollama reply may be incorrect. Use the underlying records to verify claims.
