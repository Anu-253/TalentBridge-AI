import json
from types import SimpleNamespace
from tests.conftest import make_pdf
from app.services.ai.ml_service import MLProvider
from app.config.settings import Settings, get_settings
from app.services.ai import groq_service
from app.config.database import MATCH_RESULTS


def enable(client, **kwargs):
    settings = Settings(_env_file=None, ai_provider="ml", **kwargs)
    client.app.state.ai = MLProvider(settings)
    client.app.dependency_overrides[get_settings] = lambda: settings


def test_connected_workflow(client, db, cand, rec, job):
    enable(client)
    h = cand['h']
    assert client.get('/ai/status').json()['provider'] == 'tfidf-sklearn'
    pdf = make_pdf(['React TypeScript CSS Testing REST API', '2 years experience'])
    r = client.post('/resumes', headers=h, files={'file': ('cv.pdf', pdf, 'application/pdf')})
    assert r.status_code == 201 and r.json()['parsed']['provider'] == 'tfidf-sklearn'
    assert 'React' in client.get('/candidates/me',headers=h).json()['skills']
    assert client.get('/candidates/me/dashboard',headers=h).status_code == 200
    report = client.get('/candidates/me/readiness', headers=h).json()
    assert report['provider'] == 'tfidf-sklearn' and 'React' in report['strongSkills']
    sim = client.post('/simulator/analyze',headers=h,data={'jobId':job['id']},
                      files={'original':('a.pdf',make_pdf(['Python'])), 'improved':('b.pdf',pdf)})
    assert sim.json()['result']['delta'] > 0
    submitted = client.post('/applications',headers=h,json={'jobId':job['id'],'resumeId':r.json()['id']})
    assert submitted.status_code == 201
    ranking = client.get('/jobs/'+job['id']+'/applicants',headers=rec['h']).json()
    first = ranking['items'][0]
    assert first['rank'] == 1 and first['match']['provider'] == 'tfidf-sklearn'
    assert db[MATCH_RESULTS].find_one()['score'] == first['match']['score']


def test_extract_roles(client, rec, cand):
    url = '/jobs/tools/extract-skills'
    body = {'description':'Python and SQL required. AWS preferred.'}
    assert client.post(url, json=body, headers=cand['h']).status_code == 403
    assert client.post(url, json=body, headers=rec['h']).json() == {
        'requiredSkills':['Python','SQL'], 'preferredSkills':['AWS']}


def test_private_advice(client,cand,rec,job,monkeypatch):
    enable(client, groq_enabled=False)
    url = '/candidates/me/career-advice/'+job['id']
    assert client.post(url).status_code in (401,403)
    assert client.post(url, headers=rec['h']).status_code == 403
    assert client.post(url, headers=cand['h']).status_code == 400
    url += '?consent=true'
    assert client.post(url, headers=cand['h']).status_code == 503
    enable(client,groq_enabled=True,groq_api_key='dummy')
    seen = {}
    class Fake:
        def __init__(self,**kwargs):
            self.chat = self.completions = self
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def create(self,**kwargs):
            seen.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='Try React'))])
    monkeypatch.setattr(groq_service,'Groq',Fake)
    assert client.post(url, headers=cand['h']).json()['advice'] == 'Try React'
    payload = json.loads(seen['messages'][1]['content'])
    assert set(payload) == {'score','requiredMatched','preferredMatched','requiredMissing','preferredMissing'}
    assert 'React' in payload['requiredMissing'] and 'Test Candidate' not in str(seen)
    monkeypatch.setattr(Fake,'create',lambda *a,**kw: 1/0)
    assert client.post(url,headers=cand['h']).status_code == 503


def test_description(client, cand):
    enable(client)
    url = '/candidates/me/match-description'
    h = cand['h']
    assert client.post(url,headers=h,json={'description':'Enthusiasm'}).status_code == 422
    assert client.put('/candidates/me',headers=h,json={'skills':['Python','SQL']}).status_code == 200
    response = client.post(url,headers=h,json={'description':'Python and SQL required. AWS preferred.'})
    assert response.json()['matchResult']['score'] == 84
