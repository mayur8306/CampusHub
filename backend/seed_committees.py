import os
from database import db
from datetime import datetime, timezone

def seed_committees():
    initial_committees = [
        {
            "name": "Computer Society of India",
            "code": "CSI",
            "description": "CSI is the largest and most professionally managed association of and for IT professionals in India.",
            "logo": None,
            "email": None,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "name": "Institute of Electrical and Electronics Engineers",
            "code": "IEEE",
            "description": "IEEE is the world's largest technical professional organization dedicated to advancing technology for the benefit of humanity.",
            "logo": None,
            "email": None,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
    ]

    for committee_data in initial_committees:
        existing = db.committees.find_one({"code": committee_data["code"]})
        if not existing:
            db.committees.insert_one(committee_data)
            print(f"Created committee: {committee_data['name']} ({committee_data['code']})")
        else:
            print(f"Committee already exists: {committee_data['name']} ({committee_data['code']})")

if __name__ == "__main__":
    print("Starting committee seed...")
    seed_committees()
    print("Seed complete.")

