import os

with open('frontend/event-details.html', 'r', encoding='utf-8') as f:
    content = f.read()

# I will write a completely new event-details.html that detects if the user is a student
# and adds the sidebar, or leaves it as a standalone page if not logged in.
# But it's easier to just use the student layout if they are a student.
# Let's inject a script that fetches the sidebar.
