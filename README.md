# CampusHub

**CampusHub** is a centralized college committee & event management platform. It unifies scattered Google Forms, WhatsApp groups, spreadsheets, and manual attendance mechanisms into a single, polished SaaS product tailored specifically for collegiate organizations (like CSI and IEEE).

---

## 1. Features
- **Centralized Event Listings**: Discover published events across all campus committees.
- **Smart Registrations**: Automated capacity blocking, deadline adherence, and conflict protection.
- **QR Code Attendance**: Unique UUID-generated passes for students and scanner views for committee admins.
- **Automated Certificates**: ReportLab-generated PDFs awarded instantly to students verified as attended.
- **Committee Isolation**: Complete data privacy boundaries. CSI admins cannot touch IEEE events.
- **Announcements & Galleries**: Direct-to-student platform communication and post-event media.
- **Feedback & Analytics**: Event rating loops and robust global/committee-level metric dashboards.

## 2. Roles
1. **Student**: Browses events, registers, accesses QR passes, provides feedback, claims certificates.
2. **Committee Admin**: Creates events for their specific committee, scans QR codes, manages galleries.
3. **Super Admin**: Oversees the entire platform, provisions committees, governs all admins globally.

## 3. Tech Stack & Architecture
- **Frontend**: Vanilla HTML5, CSS3, JS. Enhanced with Bootstrap 5 and Chart.js.
- **Backend**: Python 3, FastAPI, Pydantic, PyJWT (Argon2 Hashing).
- **Database**: MongoDB (via PyMongo).
- **PDF Generation**: ReportLab.
- **Assets**: Extensible Storage abstraction (Ready for S3/Cloudinary).

## 4. Folder Structure
```text
campus_hub/
├── backend/
│   ├── middleware/        # JWT Authentication and Role Guards
│   ├── routes/            # 12 separate API modules (events, auth, etc.)
│   ├── schemas/           # Pydantic input/output validation
│   ├── services/          # Token utilities
│   ├── utils/             # PDF Generators and Storage adapters
│   ├── main.py            # FastAPI Application Root
│   └── database.py        # MongoDB Atlas Client
├── frontend/
│   ├── css/               # CampusHub Custom Design System
│   ├── js/                # ApiClient, Auth, Common UI logic
│   ├── admin/             # Committee Admin dashboards
│   ├── student/           # Student dashboards
│   ├── superadmin/        # Global Admin dashboards
│   └── *.html             # Public Landing/Event pages
```

## 5. Local Setup & Running
**Prerequisites:** Python 3.10+, MongoDB Atlas cluster.

1. **Clone & Install Dependencies**:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/Scripts/activate  # (Windows)
   pip install -r requirements.txt
   ```

2. **Environment Variables**:
   Create a `.env` in the `backend/` directory:
   ```env
   MONGO_URL="mongodb+srv://<user>:<password>@cluster..."
   JWT_SECRET="your-super-secret-key"
   JWT_ALGORITHM="HS256"
   JWT_EXPIRATION_MINUTES="1440"
   CORS_ORIGINS="*"
   ```

3. **Start the Backend**:
   ```bash
   uvicorn main:app --port 8080 --reload
   ```

4. **Start the Frontend**:
   ```bash
   cd frontend
   python -m http.server 8000
   ```
   Navigate to `http://localhost:8000`.

## 6. Testing
Backend logic is heavily tested via custom Python integration suites.
```bash
cd backend
python test_jwt_role.py
python test_registrations.py
python test_attendance.py
```

## 7. Deployment Architecture
- **Frontend**: Designed to be hosted statelessly on platforms like Vercel or Netlify. `api.js` automatically maps API base URLs.
- **Backend**: Suitable for Render, Railway, or Fly.io. Ensure `CORS_ORIGINS` strictly contains the deployed frontend URI. 
- **Storage**: Hook `backend/utils/storage.py` to an object-storage provider before containerizing to ensure galleries and certificates persist across spins.

## 8. Security Notes
- `backend/middleware/permissions.py` strictly evaluates `current_user.committee_id` against the resource's `committee_id` on every mutation.
- Passwords rely entirely on heavy Argon2 hashes.
- `.env` must remain strictly ignored. 

## 9. Demo Workflow
1. Log in as a **Super Admin** to create a committee and assign a Committee Admin.
2. Log in as that **Committee Admin** to create an Event and publish it.
3. Log in as a **Student** to browse the event, register, and retrieve a QR pass.
4. Log back in as the **Committee Admin** to scan the student's QR pass.
5. Log in as the **Student** to download the newly unlocked certificate and leave a rating!

