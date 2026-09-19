import os
import re

# 1. Update backend/routes/certificates.py
certs_path = 'backend/routes/certificates.py'
with open(certs_path, 'r', encoding='utf-8') as f:
    content = f.read()

date_check = '''    if not reg.get("attended"):
        raise HTTPException(status_code=400, detail="Student must have attended the event")
        
    # Ensure event is completed
    end_date_str = event.get("end_date") or event.get("event_date")
    end_time_str = event.get("end_time") or "23:59"
    try:
        event_end = datetime.strptime(f"{end_date_str} {end_time_str}", "%Y-%m-%d %H:%M")
        if event_end > datetime.now():
            raise HTTPException(status_code=400, detail="Certificates will be available after the event is completed and attendance is verified.")
    except ValueError:
        pass
'''
if 'event_end = datetime.strptime' not in content:
    content = content.replace('    if not reg.get("attended"):\n        raise HTTPException(status_code=400, detail="Student must have attended the event")', date_check)

with open(certs_path, 'w', encoding='utf-8') as f:
    f.write(content)

# 2. Add GET /events/{event_id}/registration logic to include details?
# Actually frontend needs to load the student sidebar in event-details.html
event_details_path = 'frontend/event-details.html'
with open(event_details_path, 'r', encoding='utf-8') as f:
    html = f.read()

# Instead of changing event-details.html drastically, I will add a script tag that checks auth.
# If currentUser.role === 'student', I will inject the sidebar HTML into the DOM, hide landing nav, 
# and wrap #eventContainer in .app-layout > .app-main.

sidebar_injection = '''
        async function setupLayout() {
            if (currentUser && currentUser.role === 'student') {
                document.querySelector('.landing-nav').classList.add('d-none');
                
                const appLayout = document.createElement('div');
                appLayout.className = 'app-layout';
                
                const sidebar = document.createElement('aside');
                sidebar.className = 'app-sidebar';
                sidebar.innerHTML = 
                    <div class="sidebar-header">
                        <a href="/student/dashboard.html" class="sidebar-brand text-decoration-none">CampusHub</a>
                    </div>
                    <nav class="sidebar-nav">
                        <a href="/student/dashboard.html" class="sidebar-link">Dashboard</a>
                        <a href="/student/events.html" class="sidebar-link active">Events</a>
                        <a href="/student/registrations.html" class="sidebar-link">My Registrations</a>
                        <a href="/student/certificates.html" class="sidebar-link">Certificates</a>
                        <a href="/student/gallery.html" class="sidebar-link">Gallery</a>
                        <a href="/student/profile.html" class="sidebar-link">Profile</a>
                    </nav>
                    <div class="sidebar-footer">
                        <div class="user-info">
                            <div class="user-name" id="sidebarUserName">\</div>
                            <div class="user-role">\</div>
                        </div>
                        <button class="btn btn-outline-danger w-100 mt-3" onclick="Auth.logout()">Log Out</button>
                    </div>
                ;
                
                const appMain = document.createElement('main');
                appMain.className = 'app-main';
                
                const oldContainer = document.getElementById('eventContainer');
                oldContainer.parentNode.insertBefore(appLayout, oldContainer);
                appLayout.appendChild(sidebar);
                appLayout.appendChild(appMain);
                appMain.appendChild(oldContainer);
            }
        }
'''

if 'setupLayout()' not in html:
    html = html.replace('async function loadEvent() {', sidebar_injection + '\n        async function loadEvent() {\n            await setupLayout();')
    with open(event_details_path, 'w', encoding='utf-8') as f:
        f.write(html)

print("UX fixes applied.")
