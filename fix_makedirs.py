import os

def process_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    out = []
    skip = False
    for i, line in enumerate(lines):
        if skip:
            if line.strip() == 'pass' or line.strip() == 'except OSError:':
                continue
            else:
                skip = False
                
        if line.strip().startswith('POSTER_DIR =') or line.strip().startswith('GALLERY_DIR =') or line.strip().startswith('CERTS_DIR ='):
            continue
        if line.strip() == 'try:':
            if i+1 < len(lines) and 'os.makedirs' in lines[i+1]:
                skip = True
                continue
        if 'os.makedirs' in line:
            continue
            
        out.append(line)
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(out)

process_file('backend/routes/events.py')
process_file('backend/routes/gallery.py')
process_file('backend/utils/pdf_generator.py')
