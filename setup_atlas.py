"""Windows setup for the Docker build. No external Python packages needed."""
from pathlib import Path
from getpass import getpass
import re, secrets, os
from urllib.parse import urlsplit

def load(path):
    values={}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key,sep,value=line.partition("=")
            if sep:
                values[key.strip()]=value.strip().strip("'\"")
    return values

def setup():
    dest=Path(__file__).resolve().parent/"backend"/".env"
    if dest.exists():
        print("Keeping existing backend/.env")
        return
    source=Path.home()/"TalentBridge-AI"/"backend"/".env"
    old=load(source)
    uri=old.get("MONGODB_URI") or old.get("MONGO_URI")
    if not uri or input("Reuse Atlas settings from "+str(source)+"? [Y/n] ").lower().strip() not in ("","y","yes"):
        old={}
        uri=getpass("Paste your Atlas mongodb+srv URI (hidden): ").strip()
    try:
        host=urlsplit(uri).hostname or ""
    except ValueError:
        host=""
    if not uri.startswith("mongodb+srv://") or not host.endswith(".mongodb.net") or re.search(r"[<>\\'\s$]",uri):
        raise SystemExit("Check the Atlas SRV URI. URL-encode special characters in credentials.")
    default=old.get("MONGODB_DB") or old.get("DATABASE_NAME") or "talentbridge_dev"
    name=input("Database ["+default+"]: ").strip() or default
    if not re.fullmatch("[a-zA-Z0-9_-]{1,60}",name) or name.lower() in ("admin","config","local"):
        raise SystemExit("Invalid database name.")
    key=old.get("JWT_SECRET") or ""
    if key and (len(key)<32 or re.search(r"[\\'\s$]",key)):
        raise SystemExit("Copy the existing backend/.env manually to preserve the signing key.")
    if not key:
        print("Generating a new signing key. If this database already has MFA users, stop and copy its original backend/.env instead.")
        key=secrets.token_urlsafe(48)
    if input("Use "+name+" and create missing indexes at startup? [y/N] ").strip().lower() not in ("y","yes"):
        raise SystemExit("Setup cancelled.")
    with dest.open("x",encoding="utf-8") as f:
        os.chmod(dest,0o600)
        f.write(f"MONGODB_URI='{uri}'\nMONGODB_DB={name}\nJWT_SECRET='{key}'\n")
    print("Local settings saved. Back up backend/.env privately.")
if __name__=="__main__":
    setup()
