import sys
sys.path.append('backend')
from database import db

keep_emails = [
    'admin@campushub.edu',
    'csi.admin@campushub.edu',
    'ieee.admin@campushub.edu',
    'nss.admin@campushub.edu',
    'gdg.admin@campushub.edu'
]

result = db.users.delete_many({'role': {'$in': ['super_admin', 'committee_admin']}, 'email': {'$nin': keep_emails}})
print(f'Deleted {result.deleted_count} duplicate admin accounts.')
