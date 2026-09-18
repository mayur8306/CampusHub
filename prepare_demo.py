import os
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone

load_dotenv("backend/.env")
client = MongoClient(os.getenv("MONGO_URL"))
db = client["campushub"]

print("=== CLEANING MONGODB ===")
# 1. Clean committees
comm_del = db.committees.delete_many({"code": {"$nin": ["CSI", "IEEE"]}})
print(f"Deleted extra committees: {comm_del.deleted_count}")

committees = list(db.committees.find())
csi_id = None
ieee_id = None
for c in committees:
    if c['code'] == 'CSI':
        csi_id = str(c['_id'])
    elif c['code'] == 'IEEE':
        ieee_id = str(c['_id'])

# 2. Clean users
canonical_emails = [
    "admin@campushub.edu", 
    "student@campushub.edu", 
    "csi.admin@campushub.edu", 
    "ieee.admin@campushub.edu"
]
user_del = db.users.delete_many({"email": {"$nin": canonical_emails}})
print(f"Deleted extra users: {user_del.deleted_count}")

student = db.users.find_one({"email": "student@campushub.edu"})
student_id = str(student['_id'])

# 3. Clean other collections
cols_to_wipe = ["events", "registrations", "certificates", "announcements", "gallery", "feedback"]
for col in cols_to_wipe:
    res = db[col].delete_many({})
    print(f"Deleted {col}: {res.deleted_count}")

print("\n=== CREATING DEMO DATA ===")
# Events
now = datetime.now(timezone.utc)

csi_admin = db.users.find_one({"email": "csi.admin@campushub.edu"})
csi_admin_id = str(csi_admin['_id']) if csi_admin else ""

ieee_admin = db.users.find_one({"email": "ieee.admin@campushub.edu"})
ieee_admin_id = str(ieee_admin['_id']) if ieee_admin else ""

event1 = {
    "title": "Introduction to Quantum Computing",
    "description": "Join CSI for an exclusive session on the fundamentals of Quantum Computing. We will explore qubits, superposition, and quantum gates.",
    "committee_id": csi_id,
    "event_type": "seminar",
    "event_date": (now + timedelta(days=5)).strftime("%Y-%m-%d"),
    "start_time": "10:00",
    "end_time": "12:00",
    "venue": "Main Auditorium",
    "status": "published",
    "registration_required": True,
    "max_participants": 100,
    "created_by": csi_admin_id,
    "created_at": now,
    "updated_at": now
}
event2 = {
    "title": "Robotics & IoT Hackathon 2026",
    "description": "A 24-hour hackathon by IEEE focusing on IoT integrations with modern robotics. Build, code, and win exciting prizes!",
    "committee_id": ieee_id,
    "event_type": "hackathon",
    "event_date": (now + timedelta(days=10)).strftime("%Y-%m-%d"),
    "start_time": "09:00",
    "end_time": "09:00",
    "venue": "Lab Complex B",
    "status": "published",
    "registration_required": True,
    "max_participants": 200,
    "created_by": ieee_admin_id,
    "created_at": now,
    "updated_at": now
}
event3 = {
    "title": "Machine Learning Workshop",
    "description": "Hands-on workshop on training large language models locally. (Draft)",
    "committee_id": csi_id,
    "event_type": "workshop",
    "event_date": (now + timedelta(days=15)).strftime("%Y-%m-%d"),
    "start_time": "14:00",
    "end_time": "17:00",
    "venue": "Computer Lab 4",
    "status": "draft",
    "registration_required": True,
    "created_by": csi_admin_id,
    "created_at": now,
    "updated_at": now
}

res_e = db.events.insert_many([event1, event2, event3])
print(f"Created {len(res_e.inserted_ids)} demo events.")
e1_id = str(res_e.inserted_ids[0])
e2_id = str(res_e.inserted_ids[1])

# Registrations
reg1 = {
    "event_id": e1_id,
    "student_id": student_id,
    "status": "registered",
    "attended": False,
    "qr_token": "demo-token-1234",
    "created_at": now,
    "updated_at": now
}
reg2 = {
    "event_id": e2_id,
    "student_id": student_id,
    "status": "registered",
    "attended": False,
    "qr_token": "demo-token-5678",
    "created_at": now,
    "updated_at": now
}
res_r = db.registrations.insert_many([reg1, reg2])
print(f"Created {len(res_r.inserted_ids)} student registrations.")

print("\n=== FINAL COLLECTION COUNTS ===")
for col in ["users", "committees", "events", "registrations", "certificates", "announcements", "gallery", "feedback"]:
    print(f"{col}: {db[col].count_documents({})}")

print("\n=== CLEANING ORPHAN FILES ===")
import glob
files_cleaned = 0
for d in ['backend/static/certs', 'backend/static/gallery']:
    for f in glob.glob(os.path.join(d, '*')):
        if os.path.isfile(f) and not f.endswith('.gitkeep'):
            os.remove(f)
            files_cleaned += 1
print(f"Removed {files_cleaned} orphan files.")

