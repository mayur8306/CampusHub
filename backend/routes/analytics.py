from fastapi import APIRouter, Depends, HTTPException
from typing import Any, Dict
from bson import ObjectId
from database import db
from middleware.auth import get_current_user
from schemas.user import UserResponse

router = APIRouter(tags=["analytics"])

@router.get("/api/analytics/committee")
async def get_committee_analytics(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role != "committee_admin":
        raise HTTPException(status_code=403, detail="Not authorized")
        
    committee_id = current_user.committee_id
    cid_query = [committee_id, ObjectId(committee_id)] if ObjectId.is_valid(committee_id) else [committee_id]
    
    # Events
    events = list(db.events.find({"committee_id": {"$in": cid_query}}))
    event_ids = [str(e["_id"]) for e in events]
    
    total_events = len(events)
    published_events = sum(1 for e in events if e.get("status") == "published")
    
    # Registrations
    regs = list(db.registrations.find({"event_id": {"$in": event_ids}}))
    active_regs = [r for r in regs if r.get("status") == "registered"]
    total_registrations = len(active_regs)
    
    # Attendance
    attendees = sum(1 for r in active_regs if r.get("attended") == True)
    attendance_rate = (attendees / total_registrations * 100) if total_registrations > 0 else 0
    
    # Certificates
    certificates = db.certificates.count_documents({"event_id": {"$in": event_ids}})
    
    # Feedback
    feedback_docs = list(db.feedback.find({"event_id": {"$in": event_ids}}))
    total_feedback = len(feedback_docs)
    avg_rating = sum(f["rating"] for f in feedback_docs) / total_feedback if total_feedback > 0 else 0
    
    # Event-level details
    events_data = []
    events_by_status = {}
    for e in events:
        eid = str(e["_id"])
        st = e.get("status", "draft")
        events_by_status[st] = events_by_status.get(st, 0) + 1
        
        e_regs = [r for r in active_regs if r["event_id"] == eid]
        e_att = sum(1 for r in e_regs if r.get("attended") == True)
        e_fb = [f for f in feedback_docs if f["event_id"] == eid]
        
        events_data.append({
            "id": eid,
            "title": e.get("title"),
            "date": e.get("start_date", e.get("event_date")),
            "status": st,
            "registrations": len(e_regs),
            "attendance": e_att,
            "attendance_percentage": (e_att / len(e_regs) * 100) if len(e_regs) > 0 else 0,
            "feedback_count": len(e_fb),
            "average_rating": (sum(f["rating"] for f in e_fb) / len(e_fb)) if len(e_fb) > 0 else 0
        })
        
    rating_distribution = {1:0, 2:0, 3:0, 4:0, 5:0}
    for f in feedback_docs:
        r = f.get("rating", 0)
        if r in rating_distribution:
            rating_distribution[r] += 1
            
    return {
        "summary": {
            "total_events": total_events,
            "published_events": published_events,
            "total_registrations": total_registrations,
            "total_attendees": attendees,
            "attendance_rate": attendance_rate,
            "certificates_issued": certificates,
            "average_feedback_rating": avg_rating
        },
        "charts": {
            "events_by_status": events_by_status,
            "rating_distribution": rating_distribution
        },
        "events": events_data
    }

@router.get("/api/analytics/superadmin")
async def get_superadmin_analytics(current_user: UserResponse = Depends(get_current_user)):
    if current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not authorized")
        
    # Global counts
    students = db.users.count_documents({"role": "student"})
    committee_admins = db.users.count_documents({"role": "committee_admin"})
    
    committees = list(db.committees.find())
    events = list(db.events.find())
    
    total_events = len(events)
    
    regs = list(db.registrations.find({"status": "registered"}))
    total_registrations = len(regs)
    
    attendees = sum(1 for r in regs if r.get("attended") == True)
    
    certificates = db.certificates.count_documents({})
    
    feedback_docs = list(db.feedback.find())
    total_feedback = len(feedback_docs)
    avg_rating = sum(f["rating"] for f in feedback_docs) / total_feedback if total_feedback > 0 else 0
    
    committee_data = {}
    for c in committees:
        cid = str(c["_id"])
        committee_data[cid] = {
            "name": c.get("name"),
            "code": c.get("code"),
            "events": 0,
            "registrations": 0,
            "attendance": 0,
            "feedback_sum": 0,
            "feedback_count": 0
        }
        
    events_data = []
    
    for e in events:
        eid = str(e["_id"])
        cid = e.get("committee_id")
        
        e_regs = [r for r in regs if r["event_id"] == eid]
        e_att = sum(1 for r in e_regs if r.get("attended") == True)
        e_fb = [f for f in feedback_docs if f["event_id"] == eid]
        
        c_code = "Unknown"
        if cid in committee_data:
            committee_data[cid]["events"] += 1
            committee_data[cid]["registrations"] += len(e_regs)
            committee_data[cid]["attendance"] += e_att
            committee_data[cid]["feedback_count"] += len(e_fb)
            committee_data[cid]["feedback_sum"] += sum(f["rating"] for f in e_fb)
            c_code = committee_data[cid]["code"]
            
        events_data.append({
            "id": eid,
            "committee_code": c_code,
            "title": e.get("title"),
            "date": e.get("start_date", e.get("event_date")),
            "status": e.get("status", "draft"),
            "registrations": len(e_regs),
            "attendance": e_att,
            "attendance_percentage": (e_att / len(e_regs) * 100) if len(e_regs) > 0 else 0,
            "feedback_count": len(e_fb),
            "average_rating": (sum(f["rating"] for f in e_fb) / len(e_fb)) if len(e_fb) > 0 else 0
        })
        
    for cid in committee_data:
        cd = committee_data[cid]
        cd["average_rating"] = (cd["feedback_sum"] / cd["feedback_count"]) if cd["feedback_count"] > 0 else 0
        
    return {
        "summary": {
            "total_students": students,
            "total_committee_admins": committee_admins,
            "total_committees": len(committees),
            "total_events": total_events,
            "total_registrations": total_registrations,
            "total_attendees": attendees,
            "certificates_issued": certificates,
            "average_feedback_rating": avg_rating
        },
        "committees": committee_data,
        "events": events_data
    }

