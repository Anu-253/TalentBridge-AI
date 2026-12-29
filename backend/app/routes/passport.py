"""Public GitHub inspection. Never execute repository content or accept arbitrary hosts."""

import base64
import re
import time
from pathlib import PurePosixPath
from urllib.parse import quote

import httpx
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth.dependencies import get_candidate, get_recruiter
from app.config.database import APPLICATIONS, JOBS, get_db
from app.utils.ids import to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/passport", tags=["Skill evidence"])
STORE = "skill_passports"
LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".sql": "SQL",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".cs": "C#",
    ".rb": "Ruby",
    ".kt": "Kotlin",
    ".php": "PHP",
}
TOOLS = {
    "fastapi": "FastAPI",
    "pandas": "Pandas",
    "pyspark": "PySpark",
    "airflow": "Airflow",
    "sklearn": "Scikit-learn",
    "pymongo": "PyMongo",
    "django": "Django",
    "react": "React",
    "express": "Express",
    "pytest": "pytest",
    "flask": "Flask",
    "torch": "PyTorch",
}
IMPORT = re.compile(
    r"""^\s*(?:(?:from|import)\s+|import\s+.*?\s+from\s+['"]|(?:const|let|var)\s+.*?require\(['"])([a-zA-Z_]+)\b"""
)
IGNORE = {
    "vendor",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "__pycache__",
    "target",
}


class Scan(BaseModel):
    repository: str = Field(max_length=180)


class Grant(BaseModel):
    shared: bool


def github(client, path, end):
    if time.monotonic() >= end:
        raise httpx.TimeoutException("deadline")
    with client.stream(
        "GET", path, timeout=min(11, end - time.monotonic() + 0.01)
    ) as response:
        if response.status_code in (403, 429):
            raise HTTPException(
                429, "GitHub’s public request limit was reached. Try again later."
            )
        if response.status_code in (404, 409):
            raise HTTPException(
                404, "Check the repository name. It must be public and have a commit."
            )
        response.raise_for_status()
        buf = bytearray()
        for chunk in response.iter_bytes(65536):
            if time.monotonic() > end:
                raise httpx.TimeoutException("deadline")
            buf.extend(chunk)
            if len(buf) > 4_000_000:
                raise HTTPException(
                    413, "This repository is too large. Choose a smaller project."
                )
        import json

        return json.loads(buf)


def inspect_repo(repo):
    end = time.monotonic() + 25
    try:
        with httpx.Client(
            base_url="https://api.github.com/repos/" + repo + "/",
            headers={"User-Agent": "TalentBridge-Passport"},
            follow_redirects=False,
        ) as client:
            head = github(client, "commits/HEAD", end)
            sha = head["sha"]
            tree = head["commit"]["tree"]["sha"]
            if not all(re.fullmatch("[a-f0-9]{40}", x) for x in (sha, tree)):
                raise ValueError()
            listing = github(client, "git/trees/" + tree + "?recursive=1", end)
            files = {}
            for entry in listing["tree"]:
                p = PurePosixPath(entry["path"])
                if (
                    entry["type"] == "blob"
                    and entry.get("mode") in ("100644", "100755")
                    and not IGNORE.intersection(p.parts)
                    and 0 < entry.get("size", 0)
                    and len(str(p)) < 250
                    and ".." not in p.parts
                    and not p.is_absolute()
                    and not re.search(r"[\x00-\x1f\u202a-\u202e]", str(p))
                ):
                    files[p] = entry
            if not files:
                raise HTTPException(422, "No supported files found.")
            evidence = {}

            def record(name, p, kind, line=None):
                if name not in evidence:
                    url = (
                        "https://github.com/"
                        + repo
                        + "/blob/"
                        + sha
                        + "/"
                        + quote(str(p))
                    )
                    evidence[name] = dict(
                        skill=name,
                        path=str(p),
                        kind=kind,
                        url=url + (f"#L{line}" if line else ""),
                    )

            manifests = {"requirements.txt", "package.json", "pyproject.toml"}
            dependencies = {**TOOLS, "scikit-learn":"Scikit-learn","numpy":"NumPy","vite":"Vite",
                            "axios":"Axios","typescript":"TypeScript","uvicorn":"Uvicorn",
                            "pydantic":"Pydantic","mongoose":"Mongoose","mongodb":"MongoDB",
                            "react-dom":"React","next":"Next.js","tensorflow":"TensorFlow"}
            candidates = []
            for p, entry in files.items():
                if p.suffix in LANG and not p.name.endswith(".min.js"):
                    record(LANG[p.suffix], p, "Source file")
                    if (
                        p.suffix in (".py", ".js", ".jsx", ".ts", ".tsx")
                        and entry["size"] <= 80000
                    ):
                        candidates.append(p)
                if p.name in manifests and entry["size"]<=120000:
                    candidates.append(p)
                if p.suffix in {".html",".css",".ipynb"}:
                    record({".html":"HTML",".css":"CSS",".ipynb":"Jupyter"}[p.suffix],p,"File")
                if p.name in ("compose.yaml","compose.yml","docker-compose.yml","docker-compose.yaml"):
                    record("Docker Compose",p,"Configuration")
                if p.name == "Dockerfile":
                    record("Docker", p, "Build file")
                if p.parts[:2] == (".github", "workflows") and p.suffix in (
                    ".yaml",
                    ".yml",
                ):
                    record("GitHub Actions", p, "Workflow file")
                if (
                    re.search(r"(^|/)(tests?/|test_)|[._](spec|test)\.", str(p))
                    and p.suffix in LANG
                ):
                    record("Testing", p, "Test file")
                if p.name.lower().startswith("readme"):
                    record("Documentation", p, "README")
            scanned = 0
            for p in sorted(
                candidates,
                key=lambda x: (
                    x.name not in manifests,
                    x.name not in ("main.py", "app.py", "App.jsx", "index.js"),
                    len(x.parts),
                    str(x),
                ),
            )[:8]:
                blob = files[p]["sha"]
                if not re.fullmatch("[a-f0-9]{40}", blob):
                    continue
                try:
                    raw = github(client, "git/blobs/" + blob, end)
                    source = base64.b64decode(raw["content"]).decode("utf8", "replace")
                except (HTTPException, httpx.HTTPError, KeyError, ValueError):
                    break
                scanned += 1
                if p.name in manifests:
                    import json, tomllib
                    try:
                        if p.name=="package.json":
                            doc=json.loads(source)
                            packages=[k for group in ("dependencies","devDependencies") for k in doc.get(group,{})]
                        elif p.name=="pyproject.toml":
                            doc=tomllib.loads(source)
                            packages=doc.get("project",{}).get("dependencies",[])+list(doc.get("tool",{}).get("poetry",{}).get("dependencies",{}))
                        else:
                            packages=source.splitlines()
                        for package in packages:
                            match=re.match(r"^([a-z0-9_.-]+)",package.strip().lower())
                            if match and match[1] in dependencies:
                                record(dependencies[match[1]],p,"Declared dependency")
                    except (AttributeError,TypeError,ValueError,RecursionError):
                        pass
                    continue
                for n, line in enumerate(source.splitlines(), 1):
                    m = IMPORT.match(line[:300])
                    if m and m[1] in TOOLS:
                        record(TOOLS[m[1]], p, "Import", n)
            tips = [
                tip
                for key, tip in [
                    (
                        "Testing",
                        "Add a regression test for one failure case and document the expected result.",
                    ),
                    (
                        "GitHub Actions",
                        "Run your tests on each pull request with a CI workflow.",
                    ),
                    (
                        "Documentation",
                        "Add a README with setup steps and one working example.",
                    ),
                ]
                if key not in evidence
            ]
            if not tips:
                tips = [
                    "Document a design trade-off and link to the test that covers it."
                ]
            return dict(
                repo=repo,
                commit=sha,
                files=len(files),
                scanned=scanned,
                partial=bool(listing.get("truncated")) or scanned < len(candidates),
                evidence=list(evidence.values()),
                tips=tips,
                created=utcnow().isoformat(),
            )
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        raise HTTPException(
            502, "Could not complete the GitHub scan. Check your connection and retry."
        )


@router.get("")
def mine(c=Depends(get_candidate), db=Depends(get_db)):
    projects = list(db[STORE].find({"owner": c["_id"]}).sort("created", -1))
    signals = {e["skill"].casefold() for p in projects for e in p["report"]["evidence"]}
    return {
        "projects": [
            dict(p["report"], id=p["version"], shared=p["shared"], defense=p.get("defense")) for p in projects
        ],
        "unlinked": [s for s in c.get("skills", []) if s.casefold() not in signals],
    }


@router.post("/scan")
def scan(body: Scan, c=Depends(get_candidate), db=Depends(get_db)):
    match = re.fullmatch(
        r"(?:https://github\.com/)?([A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100})/?",
        body.repository.strip(),
    )
    if not match or match[1].split("/")[1] in (".", ".."):
        raise HTTPException(
            422,
            "Enter owner/repository or a public https://github.com/owner/repository link.",
        )
    repo = match[1].lower()
    owner = c["_id"]
    if db[STORE].count_documents({"owner": owner}) >= 5 and not db[STORE].find_one(
        {"owner": owner, "repo": repo}
    ):
        raise HTTPException(409, "Remove a project first. You can keep five projects.")
    report = inspect_repo(repo)
    # A fresh snapshot has a new version. A stale sharing button cannot publish it.
    old = db[STORE].find_one({"owner": owner, "repo": repo})
    new = {
        "owner": owner,
        "repo": repo,
        "report": report,
        "created": report["created"],
        "shared": [],
    }
    if old:
        if (
            not db[STORE]
            .replace_one(
                {"_id": old["_id"]},
                {"_id": old["_id"], **new, "version": str(ObjectId())},
            )
            .matched_count
        ):
            raise HTTPException(409, "Please refresh.")
    else:
        db[STORE].insert_one(dict(new, version=str(ObjectId())))
    return mine(c, db)


@router.delete("/{project}")
def remove(project: str, c=Depends(get_candidate), db=Depends(get_db)):
    db[STORE].delete_one({"version": project, "owner": c["_id"]})
    return mine(c, db)


@router.put("/{project}/share/{application}")
def share(
    project: str,
    application: str,
    body: Grant,
    c=Depends(get_candidate),
    db=Depends(get_db),
):
    aid = to_oid(application)
    if not db[APPLICATIONS].find_one({"_id": aid, "candidateId": c["_id"]}):
        raise HTTPException(404, "Application unavailable.")
    op = "$addToSet" if body.shared else "$pull"
    if (
        not db[STORE]
        .update_one({"version": project, "owner": c["_id"]}, {op: {"shared": str(aid), **({"defense.shared":str(aid)} if not body.shared else {})}})
        .matched_count
    ):
        raise HTTPException(404, "Project changed. Refresh your passport.")
    return mine(c, db)


@router.get("/application/{application}")
def read(application: str, r=Depends(get_recruiter), db=Depends(get_db)):
    a = db[APPLICATIONS].find_one({"_id": to_oid(application)})
    if not a or not db[JOBS].find_one({"_id": a["jobId"], "recruiterId": r["_id"]}):
        raise HTTPException(404, "Application unavailable.")
    return [
        {**{k: v for k, v in p["report"].items() if k != "tips"}, **({"practice":p["defense"]["summary"]} if str(a["_id"]) in p.get("defense",{}).get("shared",[]) else {})}
        for p in db[STORE].find({"owner": a["candidateId"], "shared": str(a["_id"])})
    ]
