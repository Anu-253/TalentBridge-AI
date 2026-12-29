"""Configure Gmail STARTTLS for the local Docker release."""
from getpass import getpass
import os
from pathlib import Path
import re
import smtplib
import ssl
from tempfile import NamedTemporaryFile
from setup_atlas import setup

def save(path,email,password):
    settings=dict(SMTP_HOST="smtp.gmail.com",SMTP_PORT="587",SMTP_USER=email,
                  SMTP_PASSWORD=password,SMTP_FROM=email)
    lines=path.read_text(encoding="utf-8-sig").splitlines()
    keep=[line for line in lines if line.partition("=")[0].strip().upper() not in settings]
    keep.extend(f"{key}={value}" for key,value in settings.items())
    with NamedTemporaryFile("w",dir=path.parent,encoding="utf-8",delete=False) as f:
        f.write("\n".join(keep)+"\n")
    tmp=Path(f.name)
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def main():
    setup()
    email=input("Gmail sender address: ").strip()
    if not re.fullmatch(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+",email):
        raise SystemExit("Check sender address.")
    password="".join(getpass("Google App Password (hidden, not your normal password): ").split())
    if not re.fullmatch("[a-zA-Z0-9]{16}",password):
        raise SystemExit("Expected the 16 characters from Google App Passwords.")
    try:
        with smtplib.SMTP("smtp.gmail.com",587,timeout=15) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(email,password)
    except smtplib.SMTPAuthenticationError:
        raise SystemExit("Google rejected the credentials. Check the account and generate a new app password.")
    except (OSError,smtplib.SMTPException):
        raise SystemExit("Could not connect to Gmail over TLS on port 587. Check your network.")
    save(Path(__file__).resolve().parent/"backend"/".env",email,password)
    print("Gmail SMTP login succeeded. Settings saved privately in backend/.env. Run Start-Atlas.cmd.")
if __name__=="__main__":
    main()
