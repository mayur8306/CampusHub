import os
import getpass
from datetime import datetime, timezone
from database import db
from services.auth_service import get_password_hash

def get_committee_id(code: str) -> str:
    committee = db.committees.find_one({"code": code})
    if not committee:
        print(f"Error: Committee {code} does not exist. Please run seed_committees.py first.")
        return None
    return str(committee["_id"])

def prompt_password(prompt_msg: str) -> str:
    while True:
        password = getpass.getpass(prompt_msg)
        confirm = getpass.getpass("Confirm password: ")
        if password == confirm and len(password) >= 6:
            return password
        if len(password) < 6:
            print("Password must be at least 6 characters.")
        else:
            print("Passwords do not match. Please try again.")

def seed_admin(name: str, email: str, role: str, committee_id: str = None):
    existing = db.users.find_one({"email": email})
    if existing:
        print(f"[{name}] account ({email}) already exists. Skipping.")
        return

    print(f"\nCreating {name}")
    password = prompt_password("Password: ")
    
    new_user = {
        "name": name,
        "email": email,
        "password_hash": get_password_hash(password),
        "role": role,
        "committee_id": committee_id,
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    db.users.insert_one(new_user)
    print(f"[{name}] created successfully.")

def seed_all_admins():
    print("Checking prerequisites...")
    csi_id = get_committee_id("CSI")
    ieee_id = get_committee_id("IEEE")
    
    if not csi_id or not ieee_id:
        print("Aborting admin seed due to missing committees.")
        return
        
    print("\n--- Seeding Admins ---")
    seed_admin(
        name="CampusHub Super Admin",
        email="admin@campushub.edu",
        role="super_admin",
        committee_id=None
    )
    
    seed_admin(
        name="CSI Committee Admin",
        email="csi.admin@campushub.edu",
        role="committee_admin",
        committee_id=csi_id
    )
    
    seed_admin(
        name="IEEE Committee Admin",
        email="ieee.admin@campushub.edu",
        role="committee_admin",
        committee_id=ieee_id
    )
    
    print("\nAdmin seed complete.")

if __name__ == "__main__":
    seed_all_admins()

