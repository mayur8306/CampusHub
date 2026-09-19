import re

student_regs_path = 'frontend/student/registrations.html'
with open(student_regs_path, 'r', encoding='utf-8') as f:
    content = f.read()

modal_html = '''    <div class="modal fade" id="regDetailModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content border-0 shadow">
          <div class="modal-header border-bottom-0 pb-0">
            <h5 class="modal-title fw-bold" id="regModalTitle">Event Details</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body py-4" id="regModalBody">
            <div class="text-center text-muted">Loading...</div>
          </div>
        </div>
      </div>
    </div>
</body>'''

if 'regDetailModal' not in content:
    content = content.replace('</body>', modal_html)

render_loop = r'''                regs.forEach(r => {
                    const col = document.createElement('div');
                    col.className = 'col-md-6 col-lg-4';
                    col.innerHTML = `
                        <div class="card h-100 border-0 shadow-sm event-card reg-card" style="cursor: pointer;" data-reg='${JSON.stringify(r).replace(/'/g, "&apos;")}'>
                            <div class="card-body p-4">
                                <div class="d-flex justify-content-between align-items-start mb-3">
                                    <span class="badge ${r.status === 'registered' ? 'bg-success' : 'bg-secondary'}">${r.status.toUpperCase()}</span>
                                    ${r.attended ? '<span class="badge bg-primary">Attended</span>' : ''}
                                </div>
                                <h5 class="fw-bold mb-2">${r.event_name}</h5>
                                <p class="text-muted small mb-4">
                                    <i class="bi bi-calendar"></i> ${new Date(r.registration_date).toLocaleDateString()}
                                </p>
                                <div class="d-flex gap-2 mt-auto" onclick="event.stopPropagation()">
                                    ${r.status === 'registered' ? `<button class="btn btn-sm btn-outline-primary flex-grow-1" onclick="viewPass('${r.id}', '${r.event_name.replace(/'/g, "\\'")}')">View Pass</button>` : ''}
                                    ${r.status === 'registered' ? `<button class="btn btn-sm btn-outline-danger" onclick="cancelRegistration('${r.id}')">Cancel</button>` : ''}
                                </div>
                            </div>
                        </div>
                    `;
                    container.appendChild(col);
                });
                
                document.querySelectorAll('.reg-card').forEach(card => {
                    card.addEventListener('click', (e) => {
                        const r = JSON.parse(e.currentTarget.getAttribute('data-reg'));
                        document.getElementById('regModalTitle').textContent = r.event_name;
                        document.getElementById('regModalBody').innerHTML = `
                            <div class="mb-3"><strong>Registration Status:</strong> <span class="badge ${r.status === 'registered' ? 'bg-success' : 'bg-secondary'}">${r.status}</span></div>
                            <div class="mb-3"><strong>Attendance:</strong> ${r.attended ? '<span class="badge bg-primary">Attended</span>' : 'Pending'}</div>
                            <div class="mb-3"><strong>Registered On:</strong> ${new Date(r.registration_date).toLocaleString()}</div>
                            ${r.status === 'registered' ? `<div class="mt-4"><button class="btn btn-primary w-100" onclick="viewPass('${r.id}', '${r.event_name.replace(/'/g, "\\'")}')">View Pass</button></div>` : ''}
                        `;
                        new bootstrap.Modal(document.getElementById('regDetailModal')).show();
                    });
                });'''

content = re.sub(r'regs\.forEach\(r => \{.*?container\.appendChild\(col\);\s*\}\);', render_loop, content, flags=re.DOTALL)

with open(student_regs_path, 'w', encoding='utf-8') as f:
    f.write(content)
