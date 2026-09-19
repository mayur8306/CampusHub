import os
import re

for root, _, files in os.walk('frontend'):
    for f in files:
        if not f.endswith('.html'):
            continue
            
        path = os.path.join(root, f)
        with open(path, 'r', encoding='utf-8') as file:
            content = file.read()
            
        # Replace empty array text
        content = re.sub(r'>No events found.*?<', '>No events available right now.<', content)
        content = re.sub(r'>No registrations found.*?<', '>No registrations available right now.<', content)
        content = re.sub(r'>You have no registrations yet.*?<', '>No registrations available right now.<', content)
        
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)

print('Done')
