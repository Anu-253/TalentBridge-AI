# Skill Evidence Passport

## Try it on Windows

1. Extract this folder separately. Stop the previous demo only when you're done with its temporary data. Launch Start-Pip.cmd or Start-Demo.cmd. Both serve the built UI.
2. Create a demo candidate and open Passport. Enter a public repository you contributed to as owner/repository or its GitHub URL. GitHub access requires internet, but no token or Ollama model is needed for the scan.
3. Open a skill tile to check the file or line at the scanned commit. Ask Pip “Show my GitHub evidence” for a summary. Keep up to five reports. Removing a project deletes the report and its permissions. Rescanning replaces it privately after a successful scan.
4. Apply to a job. In Passport select the application to compare required skills with exact signal labels across your projects. This is private. Expand Manage sharing under one project and choose Share project for the relevant application.
5. In another browser session sign in as the recruiter who owns the opening. Open Manage jobs, Applicants, then Skill Evidence Passport. The recruiter sees project evidence for this application only. Revoke access from the candidate account and reopen the panel to check. Revocation prevents future retrieval through TalentBridge. It cannot erase copies already viewed or hide public GitHub links.

## Scope

The GitHub tool follows fixed rules. It requests the latest default branch commit, inspects the file tree, and samples up to eight small source files and dependency manifests for recognized imports and dependencies. File paths, source links, signals, tips, timestamps and sharing permissions are stored in skill_passports. No source bodies are persisted. Nothing is executed, sent to an LLM for scanning or pushed. External GitHub requests reveal which public project was selected to GitHub. Avoid projects with sensitive filenames.

The scanner ignores common dependency folders and symlinks. It can miss evidence or pick up template code. It does not verify ownership, individual contributions, test success or proficiency. It never changes candidate skills, scores or application decisions. Private repos, branch URLs, large tree responses over 4 MB and authenticated GitHub access are outside this version. Public API limits may interrupt a scan. Retry later. Production deployment should add per-user quotas and caching.

## Reproduce tests

From backend with development dependencies installed, run python -m pytest -q.
For the optional QA-only browser flow, install Playwright and Chromium. From backend in PowerShell run

    $env:PYTHONPATH=".;.."
    python -m uvicorn qa.passport_fixture:app --host 127.0.0.1 --port 8000

In another PowerShell window in backend run

    $env:TEST_PASSPORT="1"
    python ../qa/browser_demo.py

This QA server substitutes fixed GitHub responses. Use the normal launchers for real repositories.
