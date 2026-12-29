# TalentBridge release rehearsal

## Upgrade on the same Windows PC

Extract to a fresh folder. Copy your working EmailOTP backend/.env privately into backend/.env before starting. Preserve the database name, JWT secret and email settings. Keep the old folder and back up the Atlas database and Docker resumes volume. Start Docker Desktop and double-click Start-Atlas.cmd. The same Compose project can replace the previous container. Keep the volume. Open http://localhost:8127/portal/.

## Two-minute presentation

1. Start with a test recruiter posting a remote, zero-experience role requiring Python and SQL in Bengaluru. Use fictional data and a mailbox you control.
2. In a separate browser profile, show candidate email verification. Ask Pip “Find Python and SQL jobs in Bengaluru”, then “Remote only”, “For freshers”, “What about Pune?” and “Clear filters”. Explain that these lookups use the database directly. Clear filters keeps the skills. Empty results are valid.
3. Scan one public project you can explain. Show the exact file linked by Passport. Explain how you made a design decision in Project Defense. Repository evidence alone cannot verify authorship.
4. Apply, switch to the recruiter, update the status and refresh the candidate tracker. End with what changed for both users.

## Before inviting real users

Test OTP delivery for both roles, reset, MFA, cross-account isolation, file persistence and restore on the actual host. Configure HTTPS, persistent uploads and a reachable model if you want generative replies. Restrict access during trials. The minute limits share a counter per client address for mail (12), other auth posts (30) and Pip posts (45). A proxy or shared campus network can group users together. Verify trusted proxy settings and limits on the host before launch. Run concurrency and latency checks there. Review logging for sensitive data. The bundled automated checks use isolated fixtures.
