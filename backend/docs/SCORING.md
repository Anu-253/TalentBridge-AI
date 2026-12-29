# Match scoring (PROVISIONAL)

Source: the existing recruiter portal (`public/recruiter/app.js` on `feature/candidate-portal`).
**Status: provisional, pending agreement with Member 4.** Weights and thresholds are environment variables.

```
score = 70 * requiredMatched/requiredTotal
      + 15 * preferredMatched/preferredTotal
      + 15 * min(candidateYears / jobExperienceMin, 1)        -> rounded half-up, 0-100
```

Rules where the portal's formula is undefined (my decisions - please confirm):

1. A component with nothing to measure (job lists no preferred skills, or no required skills) is dropped and the
   remaining weights are rescaled to total 100.
2. Experience always counts. `experienceMin = 0` gives everyone full experience credit.
3. Skills compare case-insensitively with a small alias table (`ReactJS`=`React`, `REST API`=`REST APIs`, `Node`=`Node.js`...). `app/services/skill_vocab.py`.
4. Rounding is half-up, matching JavaScript `Math.round`.

Levels: candidate-facing `Strong Match >= 80`, `Moderate Match >= 60`, else `Needs Improvement` (from `JobMatching.jsx`).
Recruiter-facing `Ready now >= 85`, `Nearly ready >= 65`, else `Developing` (from the portal). Both are returned.

Verification: `tests/test_scoring_and_parity.py` seeds the portal's sample data and asserts the API's scores, ranking,
before/after-update scores and explanation sentences are identical to what the portal's own JavaScript computes.

Config: `SCORE_WEIGHT_REQUIRED/PREFERRED/EXPERIENCE` (must sum to 100), `level_*`/`readiness_*` thresholds in
`app/config/settings.py`, `readiness_top_n` (profile-wide readiness = mean of the top N job scores).

## Placeholder derived values (mock provider only)
* Per-skill `level`: *Strong* = skill is required by the jobs considered; *Good* = candidate has it but it isn't required;
  *Needs improvement* = required and missing. `score` is just level-mapped (90/70/35, the bar widths in `Dashboard.jsx`) and is
  marked `scoreBasis: "level-mapped"`. No proficiency data exists to compute anything better.
* Recommendation `duration` is a fixed heuristic per priority and is marked `durationIsEstimate: true`.
* Dashboard "change" and "profile improvement" are real: differences against stored daily readiness snapshots (`null` until a snapshot >= 24h old exists).
