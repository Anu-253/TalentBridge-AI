# TalentBridge AI - API reference

Interactive docs: **`/docs`** (Swagger) and **`/openapi.json`**. Import `postman/TalentBridge-AI.postman_collection.json` into Postman.
All JSON field names are camelCase and match the frontend. All ids are 24-char strings. Timestamps are ISO-8601 UTC.
Protected endpoints need `Authorization: Bearer <accessToken>`.

Errors always look like `{"detail": "..."}` (validation errors, 422, carry FastAPI's list form).
Status codes: 401 not/badly authenticated, 403 wrong role or not your resource, 404 not found, 409 conflict
(duplicate email/application), 413 file too large, 415 wrong file type, 422 invalid input, 502 AI service failure, 503 DB down.

## Endpoints

| Area | Method & path | Role | Purpose |
|---|---|---|---|
| System | `GET /`, `GET /health`, `GET /ai/status` | public | root, DB ping, AI provider + scoring config |
| Auth | `POST /auth/candidate/register` `/auth/candidate/login` | public | candidate sign-up / sign-in |
| Auth | `POST /auth/recruiter/register` `/auth/recruiter/login` | public | recruiter sign-up / sign-in |
| Auth | `POST /auth/token` | public | OAuth2 form login (Swagger *Authorize*) |
| Auth | `GET /auth/me` | any | current user |
| Candidate | `GET/PUT /candidates/me` | candidate | profile (created at registration; PUT is partial) |
| Candidate | `GET /candidates/me/dashboard` | candidate | Dashboard page data |
| Candidate | `GET /candidates/me/readiness?targetJobId=` | candidate | Career Readiness page data |
| Recruiter | `GET/PUT /recruiters/me` | recruiter | recruiter + company profile |
| Recruiter | `GET /recruiters/me/dashboard`, `GET /recruiters/me/jobs` | recruiter | dashboard stats, own jobs |
| Jobs | `GET /jobs` | any | browse/search/filter/sort/paginate (+ match for candidates) |
| Jobs | `GET /jobs/filters` | any | filter dropdown options |
| Jobs | `GET /jobs/{id}` | any | details (+ match/saved/applied for candidates) |
| Jobs | `POST /jobs`, `PATCH /jobs/{id}`, `DELETE /jobs/{id}?force=` | recruiter (owner) | manage jobs |
| Applicants | `GET /jobs/{id}/applicants?status=` | recruiter (owner) | AI-ranked applicants |
| Applicants | `GET /jobs/{id}/compare?applicationIds=a&applicationIds=b` | recruiter (owner) | 2-3 applicant reports |
| Applications | `POST /applications` | candidate | apply (409 on duplicate) |
| Applications | `GET /applications/me?status=` | candidate | my applications |
| Applications | `GET /applications/{id}` | candidate/recruiter (owner) | one application |
| Applications | `PATCH /applications/{id}/status` | recruiter (owner) | `applied` / `shortlisted` / `rejected` |
| Applications | `GET /applications/{id}/report` | recruiter (owner) | detailed applicant report |
| Saved jobs | `POST/DELETE /saved-jobs/{jobId}`, `GET /saved-jobs` | candidate | save / unsave / list |
| Resumes | `POST /resumes` (multipart `file`, `applyToProfile`) | candidate | upload PDF/DOCX, extract + parse, new version |
| Resumes | `GET /resumes`, `GET /resumes/{id}`, `GET /resumes/{id}/file` | candidate / recruiter with an application | list, detail (text), download |
| Simulator | `GET /simulator/roles`, `POST /simulator/analyze` (multipart) | candidate | Resume Simulator |

`GET /jobs` query params: `q, category, location, workMode, employment, maxExperience, minSalary, savedOnly, sortBy=newest|match|salary, page, pageSize(<=100)`.
Response: `{items, total, page, pageSize}`.

## Real sample requests and responses
Captured from a live Uvicorn server + real MongoDB by `scripts/smoke_test.py` (tokens redacted).

### Candidate register
`POST /auth/candidate/register` -> **201**

Request body:
```json
{
  "fullName": "Smoke Cand",
  "email": "smoke-cand@example.com",
  "password": "Passw0rd!",
  "confirmPassword": "Passw0rd!"
}
```

Response:
```json
{
  "accessToken": "<jwt>",
  "tokenType": "bearer",
  "expiresIn": 28800,
  "user": {
    "id": "6b18fa03335612224ad12ade",
    "email": "smoke-cand-23268980@example.com",
    "role": "candidate",
    "fullName": "Smoke Cand",
    "companyName": null
  }
}
```
### Create job (recruiter)
`POST /jobs` -> **201**

Request body:
```json
{
  "title": "Senior Frontend Engineer",
  "location": "Bengaluru",
  "workMode": "Hybrid",
  "employment": "Full-time",
  "category": "Frontend",
  "experienceMin": 5,
  "salaryMin": 20,
  "salaryMax": 30,
  "requiredSkills": [
    "React",
    "TypeScript",
    "CSS",
    "Testing",
    "REST APIs"
  ],
  "preferredSkills": [
    "GraphQL",
    "Accessibility",
    "Next.js"
  ],
  "description": "Build great interfaces for our product.",
  "responsibilities": [
    "Build UI"
  ]
}
```

Response:
```json
{
  "id": "6b18fa04335612224ad12ae1",
  "recruiterId": "6b18fa03335612224ad12add",
  "title": "Senior Frontend Engineer 23268980",
  "company": "Smoke Co 23268980",
  "location": "Bengaluru",
  "workMode": "Hybrid",
  "employment": "Full-time",
  "category": "Frontend",
  "experience": "5+ years",
  "experienceMin": 5,
  "experienceMax": null,
  "salary": "20\u201330 LPA",
  "salaryMin": 20.0,
  "salaryMax": 30.0,
  "requiredSkills": [
    "React",
    "TypeScript",
    "CSS",
    "Testing",
    "REST APIs"
  ],
  "preferredSkills": [
    "GraphQL",
    "Accessibility",
    "Next.js"
  ],
  "description": "Build great interfaces for our product.",
  "responsibilities": [
    "Build UI"
  ],
  "status": "open",
  "posted": "just now",
  "createdAt": "2026-12-09T06:49:40.154229Z",
  "updatedAt": "2026-12-09T06:49:40.154229Z",
  "applicantCount": 0
}
```
### Browse jobs as a candidate (with match)
`GET /jobs` -> **200**

Response:
```json
{
  "total": 1,
  "page": 1,
  "pageSize": 20,
  "items": [
    {
      "id": "6b18fa04335612224ad12ae1",
      "recruiterId": "6b18fa03335612224ad12add",
      "title": "Senior Frontend Engineer 23268980",
      "company": "Smoke Co 23268980",
      "location": "Bengaluru",
      "workMode": "Hybrid",
      "employment": "Full-time",
      "category": "Frontend",
      "experience": "5+ years",
      "experienceMin": 5,
      "experienceMax": null,
      "salary": "20\u201330 LPA",
      "salaryMin": 20.0,
      "salaryMax": 30.0,
      "requiredSkills": [
        "React",
        "TypeScript",
        "CSS",
        "Testing",
        "REST APIs"
      ],
      "preferredSkills": [
        "GraphQL",
        "Accessibility",
        "Next.js"
      ],
      "description": "Build great interfaces for our product.",
      "responsibilities": [
        "Build UI"
      ],
      "status": "open",
      "posted": "just now",
      "createdAt": "2026-12-09T06:49:40.154000Z",
      "updatedAt": "2026-12-09T06:49:40.154000Z",
      "applicantCount": null,
      "match": {
        "score": 37,
        "percentage": 37,
        "matchLevel": "Needs Improvement",
        "readinessLevel": "Developing",
        "requiredCoverage": 40,
        "matched": [
          "React",
          "CSS"
        ],
        "missing": [
          "TypeScript",
          "Testing",
          "REST APIs"
        ],
        "matchedPreferred": [],
        "missingPreferred": [
          "GraphQL",
          "Accessibility",
          "Next.js"
        ],
        "experienceMet": false,
        "explanation": "You cover 2 of 5 required skills and none of the preferred ones. 3 years is 2 below the 5-year target. Biggest gap: TypeScript, Testing, REST APIs.",
        "provider": "mock-deterministic"
      },
      "saved": false,
      "applied": false
    }
  ]
}
```
### Apply for a job
`POST /applications` -> **201**

Request body:
```json
{
  "jobId": "<job id>",
  "coverNote": "Hello"
}
```

Response:
```json
{
  "id": "6b18fa04335612224ad12ae3",
  "jobId": "6b18fa04335612224ad12ae1",
  "candidateId": "6b18fa03335612224ad12adf",
  "status": "applied",
  "resumeId": "6b18fa04335612224ad12ae2",
  "coverNote": "Hello",
  "appliedAt": "2026-12-09T06:49:40.310952Z",
  "updatedAt": "2026-12-09T06:49:40.310952Z",
  "job": {
    "id": "6b18fa04335612224ad12ae1",
    "recruiterId": "6b18fa03335612224ad12add",
    "title": "Senior Frontend Engineer 23268980",
    "company": "Smoke Co 23268980",
    "location": "Bengaluru",
    "workMode": "Hybrid",
    "employment": "Full-time",
    "category": "Frontend",
    "experience": "5+ years",
    "experienceMin": 5,
    "experienceMax": null,
    "salary": "20\u201335 LPA",
    "salaryMin": 20.0,
    "salaryMax": 35.0,
    "requiredSkills": [
      "React",
      "TypeScript",
      "CSS",
      "Testing",
      "REST APIs"
    ],
    "preferredSkills": [
      "GraphQL",
      "Accessibility",
      "Next.js"
    ],
    "description": "Build great interfaces for our product.",
    "responsibilities": [
      "Build UI"
    ],
    "status": "open",
    "posted": "just now",
    "createdAt": "2026-12-09T06:49:40.154000Z",
    "updatedAt": "2026-12-09T06:49:40.180000Z",
    "applicantCount": null
  }
}
```
### Recruiter: ranked applicants
`GET /jobs/6b18fa04335612224ad12ae1/applicants` -> **200**

Response:
```json
{
  "jobId": "6b18fa04335612224ad12ae1",
  "jobTitle": "Senior Frontend Engineer 23268980",
  "total": 1,
  "items": [
    {
      "rank": 1,
      "applicationId": "6b18fa04335612224ad12ae3",
      "status": "applied",
      "appliedAt": "2026-12-09T06:49:40.310000Z",
      "candidate": {
        "id": "6b18fa03335612224ad12adf",
        "fullName": "Smoke Cand",
        "email": "smoke-cand-23268980@example.com",
        "headline": "Frontend Engineer",
        "experienceYears": 3.0,
        "education": "B.Tech Computer Science",
        "skills": [
          "React",
          "CSS",
          "Python",
          "TypeScript",
          "Node.js",
          "MySQL",
          "REST APIs"
        ]
      },
      "match": {
        "score": 65,
        "percentage": 65,
        "matchLevel": "Moderate Match",
        "readinessLevel": "Nearly ready",
        "requiredCoverage": 80,
        "matched": [
          "React",
          "TypeScript",
          "CSS",
          "REST APIs"
        ],
        "missing": [
          "Testing"
        ],
        "matchedPreferred": [],
        "missingPreferred": [
          "GraphQL",
          "Accessibility",
          "Next.js"
        ],
        "experienceMet": false,
        "explanation": "Smoke Cand covers 4 of 5 required skills and none of the preferred ones. 3 years is 2 below the 5-year target. Biggest gap: Testing.",
        "provider": "mock-deterministic"
      },
      "resume": {
        "version": 1,
        "updatedAt": "2026-12-09T06:49:40.295000Z",
        "allSkills": [
          "React",
          "CSS",
          "Python",
          "TypeScript",
          "Node.js",
          "MySQL",
          "REST APIs"
        ],
        "recentlyAdded": []
      }
    }
  ]
}
```
### Recruiter: applicant report
`GET /applications/6b18fa04335612224ad12ae3/report` -> **200**

Response:
```json
{
  "rank": null,
  "applicationId": "6b18fa04335612224ad12ae3",
  "status": "applied",
  "appliedAt": "2026-12-09T06:49:40.310000Z",
  "candidate": {
    "id": "6b18fa03335612224ad12adf",
    "fullName": "Smoke Cand",
    "email": "smoke-cand-23268980@example.com",
    "headline": "Frontend Engineer",
    "experienceYears": 3.0,
    "education": "B.Tech Computer Science",
    "skills": [
      "React",
      "CSS",
      "Python",
      "TypeScript",
      "Node.js",
      "MySQL",
      "REST APIs"
    ]
  },
  "match": {
    "score": 65,
    "percentage": 65,
    "matchLevel": "Moderate Match",
    "readinessLevel": "Nearly ready",
    "requiredCoverage": 80,
    "matched": [
      "React",
      "TypeScript",
      "CSS",
      "REST APIs"
    ],
    "missing": [
      "Testing"
    ],
    "matchedPreferred": [],
    "missingPreferred": [
      "GraphQL",
      "Accessibility",
      "Next.js"
    ],
    "experienceMet": false,
    "explanation": "Smoke Cand covers 4 of 5 required skills and none of the preferred ones. 3 years is 2 below the 5-year target. Biggest gap: Testing.",
    "provider": "mock-deterministic"
  },
  "resume": {
    "version": 1,
    "updatedAt": "2026-12-09T06:49:40.295000Z",
    "allSkills": [
      "React",
      "CSS",
      "Python",
      "TypeScript",
      "Node.js",
      "MySQL",
      "REST APIs"
    ],
    "recentlyAdded": []
  },
  "jobId": "6b18fa04335612224ad12ae1",
  "jobTitle": "Senior Frontend Engineer 23268980",
  "skillGap": {
    "requiredHeld": [
      "React",
      "TypeScript",
      "CSS",
      "REST APIs"
    ],
    "requiredMissing": [
      "Testing"
    ],
    "preferredHeld": [],
    "preferredMissing": [
      "GraphQL",
      "Accessibility",
      "Next.js"
    ]
  },
  "qualifications": {
    "education": "B.Tech Computer Science",
    "experienceYears": 3.0,
    "experienceTarget": 5
  },
  "suggestions": [
    {
      "skill": "Testing",
      "suggestion": "Add unit and integration tests to a portfolio repo"
    }
  ],
  "simulation": {
    "before": 65,
    "now": 65,
    "delta": 0
  }
}
```
### Candidate dashboard
`GET /candidates/me/dashboard` -> **200**

Response:
```json
{
  "candidate": {
    "id": "6b18fa03335612224ad12adf",
    "fullName": "Smoke Cand"
  },
  "readiness": {
    "score": 65,
    "level": "Nearly ready",
    "change": null,
    "profileImprovement": null,
    "basedOnJobs": 1
  },
  "skills": {
    "identified": 7,
    "strong": 4,
    "good": 3,
    "needsImprovement": 1,
    "items": [
      {
        "name": "React",
        "level": "Strong",
        "score": 90,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "CSS",
        "level": "Strong",
        "score": 90,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "Python",
        "level": "Good",
        "score": 70,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "TypeScript",
        "level": "Strong",
        "score": 90,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "Node.js",
        "level": "Good",
        "score": 70,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "MySQL",
        "level": "Good",
        "score": 70,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "REST APIs",
        "level": "Strong",
        "score": 90,
        "scoreBasis": "level-mapped"
      },
      {
        "name": "Testing",
        "level": "Needs improvement",
        "score": 35,
        "scoreBasis": "level-mapped"
      }
    ]
  },
  "jobMatches": 1,
  "openJobs": 1,
  "recommendedActions": [
    {
      "skill": "Testing",
      "title": "Improve Testing",
      "description": "Add unit and integration tests to a portfolio repo",
      "priority": "High Priority",
      "duration": "3 weeks",
      "durationIsEstimate": true
    }
  ],
  "applications": {
    "total": 1,
    "applied": 0,
    "shortlisted": 1,
    "rejected": 0
  },
  "savedJobs": 1,
  "hasResume": true,
  "provider": "mock-deterministic"
}
```
### Career readiness
`GET /candidates/me/readiness` -> **200**

Response:
```json
{
  "overallScore": 65,
  "level": "Nearly ready",
  "skills": [
    {
      "name": "React",
      "level": "Strong",
      "score": 90,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "CSS",
      "level": "Strong",
      "score": 90,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "Python",
      "level": "Good",
      "score": 70,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "TypeScript",
      "level": "Strong",
      "score": 90,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "Node.js",
      "level": "Good",
      "score": 70,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "MySQL",
      "level": "Good",
      "score": 70,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "REST APIs",
      "level": "Strong",
      "score": 90,
      "scoreBasis": "level-mapped"
    },
    {
      "name": "Testing",
      "level": "Needs improvement",
      "score": 35,
      "scoreBasis": "level-mapped"
    }
  ],
  "strongSkills": [
    "React",
    "CSS",
    "TypeScript",
    "REST APIs"
  ],
  "missingSkills": [
    "Testing"
  ],
  "recommendations": [
    {
      "skill": "Testing",
      "title": "Improve Testing",
      "description": "Add unit and integration tests to a portfolio repo",
      "priority": "High Priority",
      "duration": "3 weeks",
      "durationIsEstimate": true
    }
  ],
  "basedOnJobs": 1,
  "targetJobId": null,
  "provider": "mock-deterministic",
  "readinessChange": null,
  "profileImprovement": null
}
```
### Resume simulator (improved resume uploaded)
`POST /simulator/analyze` -> **200**

Response:
```json
{
  "job": {
    "id": "6b18fa04335612224ad12ae1",
    "title": "Senior Frontend Engineer 23268980",
    "company": "Smoke Co 23268980"
  },
  "resolvedFrom": "jobId",
  "originalSource": "latest-resume",
  "improvedSource": "upload",
  "result": {
    "before": {
      "score": 68,
      "matchLevel": "Moderate Match",
      "readinessLevel": "Nearly ready",
      "requiredCoverage": 80,
      "requiredMatched": [
        "React",
        "TypeScript",
        "CSS",
        "REST APIs"
      ],
      "requiredMissing": [
        "Testing"
      ],
      "preferredMatched": [],
      "preferredMissing": [
        "GraphQL",
        "Accessibility",
        "Next.js"
      ],
      "experienceMet": false,
      "explanation": "You cover 4 of 5 required skills and none of the preferred ones. 4 years is 1 below the 5-year target. Biggest gap: Testing.",
      "provider": "mock-deterministic"
    },
    "after": {
      "score": 85,
      "matchLevel": "Strong Match",
      "readinessLevel": "Ready now",
      "requiredCoverage": 100,
      "requiredMatched": [
        "React",
        "TypeScript",
        "CSS",
        "Testing",
        "REST APIs"
      ],
      "requiredMissing": [],
      "preferredMatched": [],
      "preferredMissing": [
        "GraphQL",
        "Accessibility",
        "Next.js"
      ],
      "experienceMet": true,
      "explanation": "You cover 5 of 5 required skills and none of the preferred ones. 6 years of experience meets the 5-year bar. No required-skill gaps.",
      "provider": "mock-deterministic"
    },
    "delta": 17,
    "skillsAdded": [
      "Testing"
    ],
    "skillsRemoved": [
      "Node.js",
      "MySQL"
    ],
    "suggestions": [
      {
        "skill": "GraphQL",
        "type": "add-if-true",
        "text": "If you genuinely have experience with GraphQL, mention it with a concrete project or role where you used it. Do not add skills you do not have."
      },
      {
        "skill": "Accessibility",
        "type": "add-if-true",
        "text": "If you genuinely have experience with Accessibility, mention it with a concrete project or role where you used it. Do not add skills you do not have."
      },
      {
        "skill": "Next.js",
        "type": "add-if-true",
        "text": "If you genuinely have experience with Next.js, mention it with a concrete project or role where you used it. Do not add skills you do not have."
      }
    ],
    "provider": "mock-deterministic"
  },
  "notice": "Scores use the same method for both resumes. Suggestions are only valid for skills you genuinely have; 
```
### Resume upload (multipart: file=cv.pdf)
`POST /resumes` -> **201**

Response:
```json
{
  "id": "6b18fa04335612224ad12ae2",
  "candidateId": "6b18fa03335612224ad12adf",
  "version": 1,
  "fileName": "cv.pdf",
  "fileType": "application/pdf",
  "sizeBytes": 1442,
  "uploadedAt": "2026-12-09T06:49:40.295929Z",
  "parsed": {
    "skills": [
      "TypeScript",
      "React",
      "Node.js",
      "CSS",
      "MySQL",
      "REST APIs"
    ],
    "education": [],
    "experienceYears": 4.0,
    "email": null,
    "phone": null,
    "wordCount": 13,
    "provider": "mock-deterministic"
  },
  "textPreview": "Smoke Cand\n4 years of experience\nReact, TypeScript, CSS3, Node, REST API, MySQL"
}
```
