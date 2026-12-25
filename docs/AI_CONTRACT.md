# AI/ML integration contract (backend <-> Member 4)

**Current state: a deterministic MOCK is active (`AI_PROVIDER=mock`). No machine-learning model is connected.**
Every AI-derived response carries `provider` (`"mock-deterministic"`), and `GET /ai/status` reports `mlConnected: false`.

Two ways to plug in the real module - no other backend code changes:

**A. In-process:** subclass `AIService` (`app/services/ai/base.py`), implement the 5 methods, register it in `app/services/ai/factory.py`.
**B. HTTP service:** run your service, set `AI_PROVIDER=http` and `AI_SERVICE_URL=http://host:port`. The backend calls (POST, JSON):

| Endpoint | Request | Response model |
|---|---|---|
| `/v1/parse-resume` | `{"text": "<extracted resume text>"}` | `ParsedResume` |
| `/v1/match` | `{"candidate": CandidateProfile, "job": JobProfile}` | `MatchResult` |
| `/v1/skill-gap` | `{"candidate", "job"}` | `SkillGapResult` |
| `/v1/readiness` | `{"candidate", "jobs": [JobProfile], "target": JobProfile\|null}` | `ReadinessResult` |
| `/v1/simulate` | `{"original": CandidateProfile, "updated": CandidateProfile\|null, "job": JobProfile}` | `SimulationResult` |

Schemas (authoritative, validated on every response): `app/services/ai/types.py`. Invalid/failed responses become HTTP 502 for the frontend.

```
CandidateProfile {displayName?, skills[], experienceYears, education[], resumeText?}
JobProfile       {jobId?, title, requiredSkills[], preferredSkills[], experienceMin, description?}
ParsedResume     {skills[], education[], experienceYears, email?, phone?, wordCount, provider}
MatchResult      {score 0-100, matchLevel, readinessLevel, requiredCoverage, requiredMatched[], requiredMissing[],
                  preferredMatched[], preferredMissing[], experienceMet, explanation, provider}
SkillGapResult   {matchedSkills[], missingRequired[], missingPreferred[], recommendations[{skill,title,description,priority,duration?,durationIsEstimate}], provider}
ReadinessResult  {overallScore, level, skills[{name,level,score,scoreBasis}], strongSkills[], missingSkills[], recommendations[], basedOnJobs, targetJobId?, provider}
SimulationResult {before: MatchResult, after?: MatchResult, delta?, skillsAdded[], skillsRemoved[], suggestions[{skill,type,text}], provider}
```

Backend behaviour to know: PDF/DOCX text extraction happens in the backend (pypdf / python-docx) - the AI module receives text.
Skills are lightly normalised by the backend before storage. Match results are stored in `match_results`; readiness
snapshots and simulations in `skill_reports`.

Open questions for Member 4: final scoring formula (see SCORING.md); batch endpoint for many jobs (dashboard currently calls `match` once per open job, capped at 200); should the AI module receive the raw file?
