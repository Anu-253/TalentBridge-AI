"""Local Windows setup. Credentials never enter the browser or command line."""
from getpass import getpass
from pathlib import Path
import os
import re
import secrets
import webbrowser
from dotenv import dotenv_values

def setup():
    dest = Path('.env')
    if dest.exists():
        return
    source = Path.home() / 'TalentBridge-AI' / 'backend' / '.env'
    values = dotenv_values(source,encoding='utf-8-sig',interpolate=False) if source.is_file() else {}
    uri = values.get('MONGODB_URI') or values.get('MONGO_URI')
    if uri and input('Use the connection from TalentBridge-AI/backend/.env? [Y/n] ').strip().lower() not in ('','y','yes'):
        uri = None
    if not uri:
        uri = getpass('Paste Atlas connection URI here (hidden): ').strip()
    if not uri.startswith(('mongodb+srv://','mongodb://')) or any(c in uri for c in ('\n','\r','<','>',"'","\\","${")):
        raise SystemExit('Check the Atlas URI. Use URL-encoded credentials and remove placeholders.')
    db = input('Development database name [talentbridge_dev]: ').strip() or 'talentbridge_dev'
    if not re.fullmatch('[a-zA-Z0-9_-]{1,60}', db) or db.lower() in ('local','admin','config'):
        raise SystemExit('Choose a development database using letters, digits, _ or -.')
    with dest.open('x',encoding='utf-8') as f:
        f.write(f"MONGODB_URI='{uri}'\nMONGODB_DB={db}\nJWT_SECRET={secrets.token_urlsafe(48)}\nAI_PROVIDER=ml\n")
    print('Created backend/.env for this copy only. To change settings edit it locally.')

def main():
    os.chdir(Path(__file__).resolve().parent)
    for key in list(os.environ):
        if key.upper() in ('MONGODB_URI','MONGO_URI','DATABASE_NAME','MONGODB_DB','JWT_SECRET','AI_SERVICE_URL','UPLOAD_DIR'):
            del os.environ[key]
    os.environ['AI_PROVIDER']='ml'
    setup()
    from test_db import main as check
    check()
    if input('Start this development database and create missing indexes? [y/N] ').strip().lower() not in ('y','yes'):
        return
    import uvicorn
    from app.main import app
    print('Open http://127.0.0.1:8000/portal/ after startup. Ctrl+C stops the server.')
    uvicorn.run(app,host='127.0.0.1',port=8000)
if __name__ == '__main__':
    main()
