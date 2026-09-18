import getpass
from datetime import datetime, timezone
import sys

# Import existing database and auth hashing utilities
from database import db
from services.auth_service import get_password_hash

def reset_super_admin_password():
    email = "admin@campushub.edu"
    
    # 1. Find admin@campushub.edu
    user = db.users.find_one({"email": email})
    
    if not user:
        print(f"Error: User {email} not found.")
        sys.exit(1)
        
    # 2. Verify its role is super_admin
    if user.get("role") != "super_admin":
        print(f"Error: User {email} is not a super_admin. Role is '{user.get('role')}'.")
        sys.exit(1)
        
    # 3. Prompt for a new password using getpass
    new_password = getpass.getpass("Enter new password for Super Admin: ")
    if not new_password:
        print("Error: Password cannot be empty.")
        sys.exit(1)
        
    # 4. Hash it using the project's existing pwdlib Argon2 setup
    password_hash = get_password_hash(new_password)
    
    # 5. Update only password_hash and updated_at
    result = db.users.update_one(
        {"email": email},
        {"$set": {
            "password_hash": password_hash,
            "updated_at": datetime.now(timezone.utc)
        }}
    )
    
    # 9. Report only that the password was reset successfully
    if result.modified_count == 1:
        print("Password was reset successfully.")
    else:
        print("Password was not changed (it might be the exact same as before).")

if __name__ == "__main__":
    reset_super_admin_password()

