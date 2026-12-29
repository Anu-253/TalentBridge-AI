"""Build a fresh local .env using only database fields from an existing file."""
from pathlib import Path
import secrets
import sys
from dotenv import dotenv_values

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to your original backend .env")
    source = Path(sys.argv[1]).resolve(strict=True)
    dest = Path(__file__).resolve().with_name(".env")
    if dest.exists():
        raise SystemExit("Existing .env preserved. Check it with python test_db.py.")
    data = dotenv_values(source, encoding="utf-8-sig", interpolate=False)
    def pick(a,b):
        values = {data[k] for k in (a,b) if data.get(k)}
        if len(values)!=1:
            raise SystemExit(f"Missing or conflicting {a}/{b}. Check your original file locally.")
        value = values.pop()
        if any(c in value for c in ('\n','\r','${')):
            raise SystemExit(f"Use a single literal value for {a}.")
        return "'" + value.replace(chr(92),chr(92)*2).replace("'",chr(92)+"'") + "'"
    uri = pick("MONGODB_URI","MONGO_URI")
    db = pick("MONGODB_DB","DATABASE_NAME")
    content = f"MONGODB_URI={uri}\nMONGODB_DB={db}\nJWT_SECRET={secrets.token_urlsafe(48)}\nAI_PROVIDER=ml\n"
    with dest.open("x", encoding="utf-8") as file:
        file.write(content)
    print("Created a separate .env with a new local signing key. Original preserved.")

if __name__ == "__main__":
    main()
