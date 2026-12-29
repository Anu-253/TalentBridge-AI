"""Scoring unit tests + parity with the recruiter portal's own JS (public/recruiter/app.js).

EXPECTED below was produced by executing the portal's calc()/why() with node on its data.js.
"""
import pytest

from app.config.settings import Settings
from app.scripts.seed import seed
from app.services.scoring import compute_match, round_half_up
from app.services.skills import dedupe_skills, display_skill, skill_key
from tests.conftest import auth

S = Settings(jwt_secret="x" * 40)

# name -> (score, score before latest resume update, explanation) - from the portal's JS
EXPECTED = {
    "Aarav Mehta": (95, 81, "Aarav Mehta covers 5 of 5 required skills and 2 of 3 preferred (Accessibility, Next.js). 6 years of experience meets the 5-year bar. No required-skill gaps."),
    "Priya Nair": (73, 59, "Priya Nair covers 4 of 5 required skills and 1 of 3 preferred (GraphQL). 4 years is 1 below the 5-year target. Biggest gap: Testing."),
    "Rohan Das": (81, 81, "Rohan Das covers 4 of 5 required skills and 2 of 3 preferred (GraphQL, Next.js). 7 years of experience meets the 5-year bar. Biggest gap: TypeScript."),
    "Sneha Iyer": (48, 34, "Sneha Iyer covers 3 of 5 required skills and none of the preferred ones. 2 years is 3 below the 5-year target. Biggest gap: TypeScript, Testing."),
    "Karthik Rao": (90, 85, "Karthik Rao covers 5 of 5 required skills and 1 of 3 preferred (PyTorch). 4 years of experience meets the 3-year bar. No required-skill gaps."),
    "Ananya Sen": (71, 57, "Ananya Sen covers 4 of 5 required skills and none of the preferred ones. 3 years of experience meets the 3-year bar. Biggest gap: Machine Learning."),
    "Vikram Joshi": (67, 67, "Vikram Joshi covers 3 of 5 required skills and 2 of 3 preferred (MLOps, Spark). 5 years of experience meets the 3-year bar. Biggest gap: Statistics, Pandas."),
    "Meera Kapoor": (90, 73, "Meera Kapoor covers 4 of 4 required skills and 1 of 3 preferred (Accessibility). 5 years of experience meets the 4-year bar. No required-skill gaps."),
    "Dev Malhotra": (56, 56, "Dev Malhotra covers 2 of 4 required skills and 2 of 3 preferred (HTML/CSS, Motion). 3 years is 1 below the 4-year target. Biggest gap: UX Research, Design Systems."),
    "Isha Verma": (95, 90, "Isha Verma covers 4 of 4 required skills and 2 of 3 preferred (HTML/CSS, Motion). 4 years of experience meets the 4-year bar. No required-skill gaps."),
}


def test_portal_parity_scores_explanations_and_before_after(client, db):
    seed(db)
    login = client.post("/auth/recruiter/login", json={"email": "demo.recruiter@example.com", "password": "Demo@12345"})
    assert login.status_code == 200
    h = auth(login.json()["accessToken"])
    jobs = client.get("/recruiters/me/jobs", headers=h).json()["items"]
    seen = {}
    for job in jobs:
        data = client.get(f"/jobs/{job['id']}/applicants", headers=h).json()
        scores = [e["match"]["score"] for e in data["items"]]
        assert scores == sorted(scores, reverse=True)            # ranked best-first
        assert [e["rank"] for e in data["items"]] == list(range(1, len(scores) + 1))
        for e in data["items"]:
            rep = client.get(f"/applications/{e['applicationId']}/report", headers=h).json()
            seen[e["candidate"]["fullName"]] = (e["match"]["score"], rep["simulation"]["before"], e["match"]["explanation"])
    assert seen == EXPECTED


def test_round_half_up_matches_js_math_round():
    assert [round_half_up(x) for x in (0.5, 1.5, 2.5, 94.4999, 94.5)] == [1, 2, 3, 94, 95]


def _m(cs, exp, req, pref, emin):
    return compute_match(candidate_skills=cs, experience_years=exp, required=req, preferred=pref,
                         experience_min=emin, settings=S)


def test_formula_70_15_15():
    m = _m(["a", "b"], 2, ["a", "b", "c", "d"], ["x", "y"], 4)
    assert m["score"] == round_half_up(70 * 2 / 4 + 15 * 0 + 15 * 0.5)  # 42.5 -> 43


def test_no_preferred_skills_redistributes_weight():
    full = _m(["a"], 5, ["a"], [], 5)
    assert full["score"] == 100
    half = _m(["a"], 5, ["a", "b"], [], 5)           # 85/100 weights: req 50% of 85 + exp 15 -> 15/85 rescaled
    assert half["score"] == round_half_up((70 / 85) * 100 * 0.5 + (15 / 85) * 100)


def test_zero_min_experience_gives_full_experience_credit():
    assert _m([], 0, ["a", "b"], ["c"], 0)["score"] == 15


def test_levels_and_flags():
    m = _m(["a"], 0, ["a"], [], 3)
    assert m["experienceMet"] is False and m["requiredMissing"] == []
    assert _m(["a", "b"], 9, ["a", "b"], ["c"], 1)["matchLevel"] == "Strong Match"
    assert _m([], 0, ["a"], [], 5)["matchLevel"] == "Needs Improvement"


def test_weights_must_sum_to_100():
    with pytest.raises(ValueError):
        Settings(jwt_secret="x" * 40, score_weight_required=60)


def test_weights_are_configurable():
    s = Settings(jwt_secret="x" * 40, score_weight_required=50, score_weight_preferred=0, score_weight_experience=50)
    r = compute_match(candidate_skills=["a"], experience_years=0, required=["a", "b"], preferred=["c"],
                      experience_min=2, settings=s)
    assert r["score"] == 25


def test_skill_normalisation():
    assert skill_key(" ReactJS ") == skill_key("react") == "react"
    assert skill_key("REST API") == skill_key("rest apis")
    assert display_skill("nodejs") == "Node.js"
    assert dedupe_skills(["react", "ReactJS", " React ", "Python", "python"]) == ["React", "Python"]
    assert display_skill("HTML/CSS") == "HTML/CSS"  # unknown skills are kept as typed
