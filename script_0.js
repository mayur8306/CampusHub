
        let eventId = new URLSearchParams(window.location.search).get('id');
        let currentUser = null;

        document.addEventListener('DOMContentLoaded', async () => {
            if (Auth.isAuthenticated()) {
                document.getElementById('navLogin').classList.add('d-none');
                document.getElementById('navSignup').classList.add('d-none');
                
                try {
                    const tokenParts = Auth.getToken().split('.');
                    if (tokenParts.length === 3) {
                        const payload = JSON.parse(atob(tokenParts[1]));
                        if (payload.role === 'committee_admin') {
                            document.getElementById('navDash').href = '/admin/dashboard.html';
                        } else if (payload.role === 'super_admin') {
                            document.getElementById('navDash').href = '/superadmin/dashboard.html';
                        }
                    }
                } catch(e) {}

                document.getElementById('navDash').classList.remove('d-none');
                try { currentUser = await Auth.getCurrentUser(); } catch(e) {}
            }

            if (!eventId) {
                document.getElementById('eventContainer').innerHTML = '<div class="alert alert-danger">No event specified.</div>';
                return;
            }

            loadEvent();
        });

        async function loadEvent() {
            const container = document.getElementById('eventContainer');
            try {
                const ev = await ApiClient.get(`/events/${eventId}`);
                
                let registrationSection = '';
                
                if (!ev.registration_required) {
                    registrationSection = '<div class="alert alert-info border-0 shadow-sm">No registration required for this event.</div>';
                } else if (ev.status !== 'published') {
                    registrationSection = '<div class="alert alert-warning border-0 shadow-sm">Registration is currently unavailable.</div>';
                } else if (!currentUser) {
                    registrationSection = `
                        <div class="card shadow-sm border-0 bg-light p-4 text-center">
                            <p class="mb-3 fw-medium">Log in to register for this event.</p>
                            <a href="/login.html" class="btn btn-primary">Log In</a>
                        </div>`;
                } else if (currentUser.role === 'student') {
                    try {
                        const myReg = await ApiClient.get(`/events/${eventId}/registration`);
                        if (myReg && myReg.status === 'registered') {
                            registrationSection = `
                                <div class="card bg-success text-white border-0 shadow-sm">
                                    <div class="card-body text-center py-4">
                                        <h5 class="mb-0 fw-bold">You are Registered!</h5>
                                        <p class="mb-0 mt-2 text-white-50">See your dashboard for your QR pass.</p>
                                    </div>
                                </div>`;
                        } else {
                            // Cancelled or doesn't exist
                            registrationSection = renderRegisterButton(ev, myReg?.status === 'cancelled');
                        }
                    } catch(e) {
                        if (e.status === 404) {
                            registrationSection = renderRegisterButton(ev, false);
                        } else {
                            registrationSection = '<div class="alert alert-danger border-0 shadow-sm">Failed to check registration status.</div>';
                        }
                    }
                } else {
                    registrationSection = '<div class="alert alert-secondary border-0 shadow-sm">Admins cannot register for events.</div>';
                }

                container.innerHTML = `
                    <div class="row g-5">
                        <div class="col-md-8">
                            ${ev.poster_url 
                                ? `<img src="${getImageUrl(ev.poster_url)}" class="img-fluid rounded-4 mb-4 w-100 shadow-sm" style="max-height: 400px; object-fit: cover;" alt="Event Poster">` 
                                : `<div class="event-img-placeholder rounded-4 mb-4 shadow-sm w-100" style="height: 300px;">${ev.title.substring(0,2).toUpperCase()}</div>`
                            }
                            <span class="badge badge-published mb-3 fs-6">${ev.committee_code}</span>
                            <span class="badge bg-secondary mb-3 ms-2 fs-6">${ev.event_type.toUpperCase()}</span>
                            <h1 class="mb-3 fw-bold display-5">${ev.title}</h1>
                            <p class="lead text-muted mb-5">${ev.start_date ? (ev.start_date === ev.end_date ? formatDate(ev.start_date) : formatDate(ev.start_date) + ' - ' + formatDate(ev.end_date)) : formatDate(ev.event_date)} • ${formatTime12h(ev.start_time)} - ${formatTime12h(ev.end_time)} • ${ev.venue}</p>
                            
                            <h4 class="fw-bold border-bottom pb-2 mb-4">About the Event</h4>
                            <p style="white-space: pre-wrap; font-size: 1.1rem; line-height: 1.7;" class="text-secondary mb-4">${ev.description}</p>
                            
                            ${ev.additional_info ? `
                            <h4 class="fw-bold border-bottom pb-2 mb-4">Additional Requirements / Info</h4>
                            <p style="white-space: pre-wrap; font-size: 1.1rem; line-height: 1.7;" class="text-secondary mb-4">${ev.additional_info}</p>
                            ` : ''}
                            
                            ${ev.website_url ? `
                            <div class="mb-4">
                                <a href="${ev.website_url}" target="_blank" class="btn btn-outline-primary">Visit Official Website</a>
                            </div>
                            ` : ''}
                        </div>
                        <div class="col-md-4">
                            <div class="sticky-top" style="top: 100px;">
                                <div class="card border-0 shadow-sm mb-4">
                                    <div class="card-body p-4">
                                        <h5 class="card-title fw-bold mb-4">Event Details</h5>
                                        <ul class="list-unstyled mb-0 text-muted">
                                            <li class="mb-3 d-flex align-items-center">
                                                <span class="fs-5 me-3">📍</span> 
                                                <span><strong>Venue:</strong><br>${ev.venue}</span>
                                            </li>
                                            ${ev.registration_deadline ? `
                                            <li class="mb-3 d-flex align-items-center">
                                                <span class="fs-5 me-3">⏰</span> 
                                                <span><strong>Deadline:</strong><br>${formatDate(ev.registration_deadline)}</span>
                                            </li>` : ''}
                                            ${ev.max_participants ? `
                                            <li class="mb-0 d-flex align-items-center">
                                                <span class="fs-5 me-3">👥</span> 
                                                <span><strong>Capacity:</strong><br>${ev.max_participants} students</span>
                                            </li>` : ''}
                                        </ul>
                                    </div>
                                </div>
                                <div id="actionSection">
                                    ${registrationSection}
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            } catch (err) {
                container.innerHTML = `<div class="empty-state text-danger">${err.message || 'Failed to load event details.'}</div>`;
            }
        }

        function renderRegisterButton(ev, isReRegister) {
            return `
                <div class="card border-0 shadow-sm bg-primary text-white">
                    <div class="card-body text-center p-4">
                        <h5 class="mb-3 fw-bold">${isReRegister ? 'Want to rejoin?' : 'Ready to join?'}</h5>
                        <button id="registerBtn" class="btn btn-light w-100 fw-bold text-primary" onclick="registerForEvent()">${isReRegister ? 'Re-register Now' : 'Register Now'}</button>
                        <div id="regError" class="text-white-50 small mt-2 d-none"></div>
                    </div>
                </div>`;
        }

        async function registerForEvent() {
            const btn = document.getElementById('registerBtn');
            const errDiv = document.getElementById('regError');
            btn.disabled = true;
            btn.textContent = 'Registering...';
            errDiv.classList.add('d-none');
            
            try {
                await ApiClient.post(`/events/${eventId}/register`, {});
                try {
                    localStorage.setItem('campushub_registration_updated', Date.now().toString());
                } catch(e) {}
                loadEvent(); // reload details to show Registered state
                showToast('Successfully registered!', 'success');
            } catch (err) {
                errDiv.textContent = err.message || 'Registration failed';
                errDiv.classList.remove('d-none');
                btn.disabled = false;
                btn.textContent = 'Register Now';
            }
        }
    