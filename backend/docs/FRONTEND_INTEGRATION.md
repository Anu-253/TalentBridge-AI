# Frontend integration guide

The frontend branches were **not modified**. This maps each screen to the API so the frontend owners can wire it up.
`src/services/api.js` already points to `VITE_API_BASE_URL` or `http://localhost:8000`; CORS allows `http://localhost:5173` (change `CORS_ORIGINS` if your dev port differs).

| Screen (file) | Calls | Notes |
|---|---|---|
| CandidateLogin.jsx - register | `POST /auth/candidate/register` `{fullName,email,password,confirmPassword}` | returns `{accessToken, user}`; store token, send `Authorization: Bearer` |
| CandidateLogin.jsx - login | `POST /auth/candidate/login` `{email,password}` | 403 if the account is a recruiter |
| RecruiterLogin.jsx | `POST /auth/recruiter/register` `{recruiterName,companyName,email,password,confirmPassword}`, `POST /auth/recruiter/login` | |
| Dashboard.jsx | `GET /candidates/me/dashboard` | `candidate.fullName`, `readiness{score,level,change,profileImprovement}`, `skills{identified,strong,good,needsImprovement,items[{name,level,score}]}`, `jobMatches`, `recommendedActions[]`, `applications`, `savedJobs` |
| CareerReadiness.jsx | `GET /candidates/me/readiness[?targetJobId=]` | `overallScore`, `skills[{name,level,score}]`, `strongSkills`, `missingSkills`, `recommendations[{title,description,priority,duration}]` |
| JobMatching.jsx | `GET /jobs?q=&category=&location=&sortBy=match\|salary\|newest&savedOnly=`, `GET /jobs/filters`, `POST/DELETE /saved-jobs/{id}`, `POST /applications` | each job has the existing fields (`workMode, experience, salary, employment, category, posted, requiredSkills, preferredSkills, description, responsibilities`) plus `match{score,percentage,matchLevel,matched,missing,...}`, `saved`, `applied`. The list is wrapped: `{items,total,page,pageSize}` |
| ResumeSimulator.jsx | `GET /simulator/roles`, `POST /simulator/analyze` (multipart: `jobId` or `targetRole`, `original`, `improved`) | `result.before.score`, `result.after.score`, `result.delta`, `result.suggestions[]` |
| Recruiter portal - dashboard | `GET /recruiters/me/dashboard` | |
| Recruiter portal - ranked list | `GET /jobs/{id}/applicants[?status=shortlisted]` | `rank, match.score, match.explanation, candidate{...}, resume{version,updatedAt,recentlyAdded}` |
| Recruiter portal - report dialog | `GET /applications/{id}/report` | `skillGap, qualifications, suggestions, simulation{before,now,delta}` |
| Recruiter portal - compare | `GET /jobs/{id}/compare?applicationIds=..` (2-3) | |
| Recruiter portal - shortlist/reject | `PATCH /applications/{id}/status` `{status}` | re-sending `applied` clears the decision |
| Recruiter portal - post a role | `POST /jobs` | portal `req/nice/min/loc/t/co` map to `requiredSkills/preferredSkills/experienceMin/location(+workMode)/title/company` |

## Decisions the frontend team should know
1. **Single score.** `match.percentage` equals the unified 70/15/15 `score`. The candidate page's old client-side number was required-skills coverage only; that value is still available as `match.requiredCoverage`.
2. **Skill level scores are placeholders** (see SCORING.md) until Member 4's module is connected.
3. Resume upload: **PDF and DOCX** only (the UI also lists `.doc`; legacy `.doc` is rejected with 415 and a clear message).
4. Job `posted` is a server-computed label ("2 days ago"); `createdAt` is the timestamp.

## Problems found in the frontend branches (not changed; for their owners)
* `feature/candidate-portal`: `App.jsx` imports `./pages/Welcome`, and the login pages import `CandidateLogin.css` / `RecruiterLogin.css`; none of these files exist in any branch, so `vite build` cannot succeed as pushed.
* `Dashboard.jsx` links to `/career-readiness` and `/job-matching` (missing the `/candidate` prefix), which the wildcard route redirects to `/`.
* The recruiter portal is a static iframe page with hardcoded `data.js`, duplicated on two branches; "Post a role" is a stub.
