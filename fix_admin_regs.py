import re

admin_regs_path = 'frontend/admin/registrations.html'
with open(admin_regs_path, 'r', encoding='utf-8') as f:
    content = f.read()

modal_html = '''    <div class="modal fade" id="studentDetailModal" tabindex="-1">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content border-0 shadow">
          <div class="modal-header border-bottom-0 pb-0">
            <h5 class="modal-title fw-bold" id="studentModalTitle">Registration Details</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body py-4" id="studentModalBody">
            <div class="text-center text-muted">Loading...</div>
          </div>
        </div>
      </div>
    </div>
</body>'''

if 'studentDetailModal' not in content:
    content = content.replace('</body>', modal_html)

render_loop = '''            filtered.forEach(r => {
                const tr = document.createElement('tr');
                tr.innerHTML = \
                    <td>
                        <a href="#" class="text-primary text-decoration-none fw-medium student-link" data-reg='\'>
                            \
                        </a><br>
                        <small class="text-muted">\</small>
                    </td>
                    <td class="align-middle">\</td>
                    <td class="align-middle">\</td>
                    <td class="align-middle">
                        \
                    </td>
                \;
                tbody.appendChild(tr);
            });
            
            document.querySelectorAll('.student-link').forEach(link => {
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    const r = JSON.parse(e.currentTarget.getAttribute('data-reg'));
                    document.getElementById('studentModalTitle').textContent = r.student_name || 'Student';
                    document.getElementById('studentModalBody').innerHTML = \
                        <div class="mb-3"><strong>Email:</strong> \</div>
                        <div class="mb-3"><strong>Event:</strong> \</div>
                        <div class="mb-3"><strong>Status:</strong> \</div>
                        <div class="mb-3"><strong>Attendance:</strong> \</div>
                    \;
                    new bootstrap.Modal(document.getElementById('studentDetailModal')).show();
                });
            });'''

content = re.sub(r'filtered\.forEach\(r => \{.*?tbody\.appendChild\(tr\);\s*\}\);', render_loop, content, flags=re.DOTALL)

with open(admin_regs_path, 'w', encoding='utf-8') as f:
    f.write(content)

