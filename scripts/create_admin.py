from pathlib import Path
import sys
from getpass import getpass
from sqlalchemy import select, func
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.database.session import SessionLocal
from backend.models.organization import Organization
from backend.models.user import User
from backend.utils.password import hash_password

def main():
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(User)) or db.scalar(select(func.count()).select_from(Organization)):
            raise SystemExit("Initial account already exists; no changes made.")
        name=input("Organization name: ").strip(); full_name=input("Administrator name: ").strip(); email=input("Login email: ").strip().lower()
        if not (1<=len(name)<=150 and 1<=len(full_name)<=100 and 3<=len(email)<=254 and "@" in email):
            raise SystemExit("Invalid details; no changes made.")
        password=getpass("Password (8–256 characters): ")
        if password!=getpass("Repeat password: "):
            raise SystemExit("Passwords did not match; no changes made.")
        hashed=hash_password(password)
        org=Organization(name=name,code="LOCAL")
        db.add(org); db.flush()
        db.add(User(organization_id=org.id, full_name=full_name,email=email,password_hash=hashed,role="admin"))
        db.commit()
    print("Administrator created. Sign in using your chosen credentials.")

if __name__=="__main__": main()
