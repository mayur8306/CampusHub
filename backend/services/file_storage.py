from database import db
from gridfs import GridFS
from bson import ObjectId
import io

fs = GridFS(db, collection='campushub_files')

def upload_file(file_bytes: bytes, filename: str, content_type: str = None) -> str:
    \"\"\"Uploads a file to GridFS and returns the ObjectId string.\"\"\"
    file_id = fs.put(file_bytes, filename=filename, content_type=content_type)
    return str(file_id)

def get_file(file_id: str):
    \"\"\"Retrieves a file from GridFS by ID.\"\"\"
    try:
        return fs.get(ObjectId(file_id))
    except Exception:
        return None

def delete_file(file_id: str):
    \"\"\"Deletes a file from GridFS by ID.\"\"\"
    try:
        fs.delete(ObjectId(file_id))
    except Exception:
        pass
