from tests.test_resumes import up, make_pdf
from app.services.ai.base import AIServiceError
import docx
import io

def test_document_table(client,cand):
    document=docx.Document()
    document.add_table(rows=1,cols=1).cell(0,0).text='Python SQL'
    out=io.BytesIO()
    document.save(out)
    result=up(client,cand,out.getvalue(),'skills.docx')
    assert {'Python','SQL'} <= set(result.json()['parsed']['skills'])

def test_submitted_version_only(client, cand, rec, job):
    first=up(client,cand,make_pdf(['Python'])).json()
    second=up(client,cand,make_pdf(['React'])).json()
    r=client.post('/applications',headers=cand['h'],json={'jobId':job['id'],'resumeId':first['id']})
    assert r.status_code==201
    assert client.get('/resumes/'+second['id'],headers=rec['h']).status_code==404
    result=client.get('/applications/'+r.json()['id']+'/report',headers=rec['h']).json()
    assert result['resume']['version']==1 and result['candidate']['skills']==['Python']

def test_retry_after_provider_error(client,cand,job,monkeypatch):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    def fail(*a,**kw):
        raise AIServiceError('offline')
    with monkeypatch.context() as m:
        m.setattr(client.app.state.ai,'match',fail)
        assert client.post('/applications',headers=cand['h'],json={'jobId':job['id']}).status_code==502
    assert client.post('/applications',headers=cand['h'],json={'jobId':job['id']}).status_code==201

def test_served_frontend(client):
    assert 'id="root"' in client.get('/portal/').text

def test_location_on_application(client, cand, rec, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    def update(city):
        assert client.put('/candidates/me', headers=cand['h'], json={'location': city}).status_code == 200
    update('Pune')
    assert client.post('/applications', headers=cand['h'], json={'jobId':job['id']}).status_code == 201
    update('Bengaluru')
    path = '/jobs/'+job['id']+'/applicants'
    assert client.get(path, headers=rec['h']).json()['items'][0]['candidate']['location'] == 'Pune'
    assert client.get(path, headers=cand['h']).status_code == 403
