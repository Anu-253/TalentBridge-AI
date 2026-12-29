import pytest
from app.services.ai.ml_service import MLProvider, CandidateProfile, JobProfile, Settings
from app.services.job_parser import parse_requirements

@pytest.fixture
def ai():
    return MLProvider(Settings(_env_file=None, readiness_top_n=1))

@pytest.mark.parametrize('description', [
    'Python and SQL required. AWS preferred.',
    'Required: Python, SQL\nNice to have: AWS',
    'Must-have skills:\n- Python\n- SQL\nPreferred skills:\nAWS',
    'Python and SQL required, AWS optional',
    'Python and SQL required; AWS not required',
])
def test_optional(ai, description):
    job = JobProfile(description=description)
    candidate = CandidateProfile(skills=['Python','SQL'])
    result = ai.match(candidate, job)
    assert result.requiredCoverage == 100 and result.requiredMissing == []
    assert result.preferredMissing == ['AWS'] and result.score == 84
    assert ai.skill_gap(candidate,job).missingPreferred == ['AWS']
    assert ai.career_readiness(candidate,[],job).missingSkills == []

def test_priority(ai):
    job = JobProfile(requiredSkills=['C++','C#','JS'], preferredSkills=['JavaScript'],description='AWS required')
    c = CandidateProfile(skills=['C++','C#','JavaScript','Rust'])
    assert ai.match(c,job).score == 100
    c.skills.remove('C#')
    assert ai.match(c,job).requiredMissing == ['C#']

def test_top_jobs(ai):
    c = CandidateProfile(skills=['Python'])
    jobs = [JobProfile(requiredSkills=[x]) for x in ('Java','Python')]
    assert ai.career_readiness(c,jobs).overallScore == 100

def test_simulation(ai):
    c = CandidateProfile(skills=['Python'])
    j = JobProfile(requiredSkills=['Python','SQL'])
    updated = CandidateProfile(skills=['Python','SQL'])
    result = ai.simulate(c,updated,j)
    assert result.delta == 100 - result.before.score > 0
    assert result.skillsAdded == ['SQL']
    assert ai.simulate(c,None,j).after is None

def test_parse(ai):
    parsed = ai.parse_resume('Python and SQL. 2 years experience.')
    assert parsed.skills == ['Python','SQL'] and parsed.experienceYears == 2

def test_no_false_degree(ai):
    assert ai.parse_resume("Initiative and positive attitude").education == []

def test_inline():
    assert parse_requirements("Python required and AWS preferred") == (["Python"],["AWS"])

def test_order_and_noise(ai):
    job = JobProfile(requiredSkills=['Python','SQL'])
    def score(items):
        return ai.match(CandidateProfile(skills=items),job).score
    assert score(['SQL']) == score(['SQL','SQL','Rust']) < score(['SQL','Python'])

def test_default_ml(monkeypatch):
    monkeypatch.delenv("AI_PROVIDER",raising=False)
    from app.services.ai.factory import build_ai_service
    assert build_ai_service(Settings(_env_file=None)).provider_name == "tfidf-sklearn"
