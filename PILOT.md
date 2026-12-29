# TalentBridge • Floating chat edition

Stop the previous server with Ctrl+C. Extract this release into its own folder and double-click Start-Demo.cmd. Open the browser address shown by the demo launcher (normally port 8126) and register fictional candidate and recruiter accounts in separate browser profiles. Demo data resets when the server stops. For Atlas migration see START-HERE.md.

## Try it

Choose Ask Pip at the bottom right of any signed-in dashboard or workspace screen. Use the arrow to send. Escape closes the window. The reset icon clears this account's chat in this tab. Up to ten exchanges remain in session storage across portal navigation. Use Sign out when finished.

- Candidate: add Python and SQL on Profile or upload a sample résumé. Ask “Find Python jobs in Bengaluru”, then “Explain my match” or “What skills am I missing?” The explanation uses today's profile. Application snapshots can differ. “My applications” shows recent statuses.
- Recruiter: ask “Who needs review?”, “Show my pipeline” or “Applicants with Python and SQL”. The last check uses exact skill names from submitted profile snapshots. You can only see your own openings.
- Both: “Daily brief” runs several checks. Choose Watch results after an individual check for a one-minute refresh on the visible page. A changed summary shows New activity. Navigating away can stop monitoring. No email, push, background worker or automatic hiring action.

## Limits and privacy

The local chat recognizes supported phrases, skills, roles and locations. It uses authenticated POST /agents/run tools. It cannot answer arbitrary questions. Each check shows up to three summaries from the latest 50 filtered roles. Application updates cover all candidate applications. Existing TF-IDF and weighted matching order unapplied openings. An absent skill is a prompt for verification. It does not prove lack of ability.

Optional Groq planning for multi-check briefs requires AGENT_PLANNER=true and GROQ_API_KEY in backend/.env. Set GROQ_MODEL to a model available on your account and restart. The planner receives role, available tool names and counts only. It chooses order. Invalid choices or provider failures fall back to local rules. Live provider calls were not tested. Leave GROQ_ENABLED off for local scoring.

Dashboard totals reflect loaded data. Use Refresh after another user makes changes. Landing-page scores are rotating examples with a pause button. Reduced-motion preferences disable automatic rotation and number animation.

Before public launch, review authentication, session handling, rate limits, private file storage, retention, monitoring and deployment configuration. Use fictional profiles for testing.
