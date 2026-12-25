"""Exercise the P0 HTTP client against the local service in memory."""
import json
import httpx
from fastapi.testclient import TestClient
from app.services.ai.http_provider import HttpAIService
from app.services.ai.types import CandidateProfile, JobProfile
from server import app

def check():
    c = CandidateProfile(skills=["Python"], experienceYears=2)
    u = CandidateProfile(skills=["Python","SQL"], experienceYears=2)
    j = JobProfile(jobId="sample-1", title="Data Engineer", requiredSkills=["Python","SQL"], preferredSkills=["AWS"], experienceMin=2)
    with TestClient(app) as client:
        api = HttpAIService("http://testserver", transport=httpx.MockTransport(lambda req: client.post(req.url.path,json=json.loads(req.content))))
        with api._client:
            api._client.event_hooks["response"].append(lambda r: print(r.request.url.path, r.status_code))
            api.parse_resume("Python and SQL. 2 years experience.")
            api.match(c,j)
            api.skill_gap(c,j)
            api.career_readiness(c,[j],j)
            api.career_readiness(c,[],None)
            result = api.simulate(c,u,j)
            assert result.after and result.delta == result.after.score - result.before.score
            api.simulate(c,None,j)
    print("All five endpoint contracts passed.")

if __name__ == "__main__":
    check()
