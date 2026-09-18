import os
import sys
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))
from services.auth_service import get_password_hash, verify_password

load_dotenv("backend/.env")
client = MongoClient(os.getenv("MONGO_URL"))
db = client["campushub"]

# Update password for student
email = "student@campushub.edu"
new_password = "CampusTest@2026"
new_hash = get_password_hash(new_password)

res = db.users.update_one(
    {"email": email},
    {"$set": {"password_hash": new_hash}}
)
print(f"Update Result: modified {res.modified_count} user(s)")

# Verify login
user = db.users.find_one({"email": email})
if user and verify_password(new_password, user["password_hash"]):
    print("Verification: SUCCESS - password authenticates correctly.")
else:
    print("Verification: FAILED - password mismatch.")

