import re

with open('frontend/admin/events.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Add a "Remove Poster" button in the modal
html = html.replace(
    'accept="image/jpeg,image/png,image/webp">',
    'accept="image/jpeg,image/png,image/webp">\n                                <button type="button" class="btn btn-sm btn-outline-danger mt-2 d-none" id="btnRemovePoster" onclick="removePoster()">Remove Current Poster</button>'
)

script_add = """
        function removePoster() {
            document.getElementById('evPosterExistingUrl').value = '';
            document.getElementById('evPosterFile').value = '';
            document.getElementById('btnRemovePoster').classList.add('d-none');
            showToast('Poster staged for removal. Save event to apply.', 'info');
        }
"""
if 'function removePoster' not in html:
    html = html.replace('async function saveEvent', script_add + '\n        async function saveEvent')

# Show/hide button when opening modal
show_btn = """
            if (ev && ev.poster_url) {
                document.getElementById('btnRemovePoster').classList.remove('d-none');
            } else {
                document.getElementById('btnRemovePoster').classList.add('d-none');
            }
"""
html = html.replace('document.getElementById(\'evPosterFile\').value = \'\';', 'document.getElementById(\'evPosterFile\').value = \'\';' + show_btn)

with open('frontend/admin/events.html', 'w', encoding='utf-8') as f:
    f.write(html)
print("Done")
