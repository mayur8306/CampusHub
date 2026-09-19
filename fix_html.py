import re

with open('frontend/event-details.html', 'r', encoding='utf-8') as f:
    content = f.read()

bad = """                sidebar.innerHTML = 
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
                ;"""

good = """                sidebar.innerHTML = `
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
                            <div class="user-name" id="sidebarUserName">${currentUser.name}</div>
                            <div class="user-role">Student</div>
                        </div>
                        <button class="btn btn-outline-danger w-100 mt-3" onclick="Auth.logout()">Log Out</button>
                    </div>
                `;"""

content = content.replace(bad, good)

with open('frontend/event-details.html', 'w', encoding='utf-8') as f:
    f.write(content)
