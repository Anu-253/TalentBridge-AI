# Test Project Defense in the local demo

Stop the older demo with Ctrl+C when ready to lose its temporary data. Open Docker Desktop and Ollama. In PowerShell in the folder containing compose.yaml run

    $env:TB_PIP_LOCAL="true"
    docker compose up --build

Visit http://localhost:8126/portal/ after startup. Docker Desktop uses host.docker.internal to reach the optional qwen2.5:3b model. If the model cannot be reached, the interview still works with guided prompts and practice tips. Start-Pip.cmd is a native Windows alternative. Run only one launcher at a time.

1. Register a test candidate. Open Ask Pip and try dictating “Find jobs in Bengaluru.” Allow microphone access, review the English transcript and send. If speech recognition isn't available, type instead. Your browser may process audio remotely.
2. Open Passport and scan a public repository you contributed to, such as Anu-253/TalentBridge-AI. Scanning needs internet. The project must be scanned before an interview.
3. Under its evidence, choose Defend my project. Each of five rounds links to the scanned commit. Explain your contribution, architecture, trade-offs, reliability and testing. Dictate or type, then edit before submitting. Use Previous feedback to review the last response. Submitted rounds resume when you revisit Passport during this demo session.
4. Select Finish interview. Open Private answers and coaching. Local AI feedback indicates a model response. Practice tip indicates the guided fallback. The model receives the current answer, question and evidence references, not the complete repository. Don't include secrets. The local fallback uses TF-IDF retrieval over skill and path labels and topic prompts.
5. The practice summary counts two possible English keyword cues per topic. For instance, the testing round checks for expected results and boundary cases. These counts are approximate and can miss paraphrases. They do not evaluate correctness, verify authorship, change match scores or rank applicants.
6. Optional sharing test. In a separate browser session register a recruiter and post a role. As the candidate, add profile skills, apply and open Passport. In Manage sharing share the project with that application. Then explicitly choose Share summary. As the recruiter open Jobs, Applicants and Skill Evidence Passport. Only the date, topics and counts are added to the project evidence. Revoke summary as the candidate, then reopen the recruiter's evidence panel to verify. Revocation prevents future access, not copies already seen.
7. Restart replaces this project's interview and revokes its summary shares. Rescanning or deleting the project clears its interview and sharing. Demo data is temporary and disappears when the server stops.

QA: The included browser exercise uses a simulated microphone and GitHub fixture. Backend tests simulate Ollama replies and timeouts. See PASSPORT.md for test commands. No live deployment is configured.
