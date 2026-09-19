function showToast(message, type = 'success') {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        document.body.appendChild(container);
    }
    
    const toast = document.createElement('div');
    const bgClass = type === 'success' ? 'bg-success' : type === 'error' ? 'bg-danger' : 'bg-primary';
    toast.className = `toast align-items-center text-white ${bgClass} border-0 show mb-2`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    toast.innerHTML = `
      <div class="d-flex">
        <div class="toast-body">
          ${message}
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.parentElement.parentElement.remove()"></button>
      </div>
    `;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

function formatDate(dateString) {
    if (!dateString) return '';
    return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
    });
}

function formatTime12h(timeStr) {
    if (!timeStr) return '';
    const [h, m] = timeStr.split(':');
    const date = new Date();
    date.setHours(h, m, 0);
    return date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true });
}

function getImageUrl(url) {
    if (!url) return '';
    if (url.startsWith('http')) return url;
    // Assuming ApiClient.baseUrl is defined as http://host:port/api
    const base = typeof ApiClient !== 'undefined' ? ApiClient.baseUrl.replace('/api', '') : '';
    return base + (url.startsWith('/') ? url : '/' + url);
}

function getStatusBadge(status) {
    const s = status ? status.toLowerCase() : 'unknown';
    const badgeClass = `badge badge-${s}`;
    const displayStatus = s.charAt(0).toUpperCase() + s.slice(1);
    return `<span class="${badgeClass}">${displayStatus}</span>`;
}

// Global UI setup
document.addEventListener('DOMContentLoaded', () => {
    // Attach logout handlers
    const logoutBtns = document.querySelectorAll('[data-action="logout"]');
    logoutBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            Auth.logout();
        });
    });

    // Inject Super Admin sidebar if applicable
    if (typeof Auth !== 'undefined' && Auth.getToken()) {
        try {
            const token = Auth.getToken();
            const payload = JSON.parse(atob(token.split('.')[1]));
            if (payload.role === 'super_admin') {
                const sidebarNav = document.querySelector('.sidebar-nav');
                if (sidebarNav) {
                    sidebarNav.innerHTML = `
                        <a href="/superadmin/dashboard.html" class="sidebar-link">Dashboard</a>
                        <a href="/superadmin/committees.html" class="sidebar-link">Committees</a>
                        <a href="/superadmin/admins.html" class="sidebar-link">Admins</a>
                        <a href="/admin/events.html" class="sidebar-link">Events</a>
                        <a href="/admin/registrations.html" class="sidebar-link">Registrations</a>
                        <a href="/admin/attendance.html" class="sidebar-link">Attendance</a>
                        <a href="/admin/certificates.html" class="sidebar-link">Certificates</a>
                        <a href="/admin/announcements.html" class="sidebar-link">Announcements</a>
                        <a href="/admin/gallery.html" class="sidebar-link">Gallery</a>
                        <a href="/admin/feedback.html" class="sidebar-link">Feedback</a>
                        <a href="/admin/analytics.html" class="sidebar-link">Analytics</a>
                    `;
                }
            }
        } catch (e) {
            console.error(e);
        }
    }

    // Sidebar active state mapping based on URL
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.sidebar-link, .nav-link');
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
});

async function updateUserIdentity(user) {
    const el = document.getElementById('userName');
    if (!el) return;
    if (user.role === 'super_admin') {
        el.textContent = 'Super Admin';
    } else if (user.role === 'committee_admin') {
        try {
            const committees = await ApiClient.get('/committees');
            const myCommittee = committees.find(c => c.id === user.committee_id);
            if (myCommittee) {
                el.textContent = myCommittee.name + ' Admin';
            } else {
                el.textContent = 'Committee Admin';
            }
        } catch(e) {
            el.textContent = 'Committee Admin';
        }
    } else {
        el.textContent = user.name;
    }
}
