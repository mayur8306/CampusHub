import os
import shutil
from typing import Optional

# Cloudinary/S3 stub (for future deployment)
# import cloudinary
# import cloudinary.uploader

class StorageManager:
    """
    Abstracts file storage so it can be swapped for Cloudinary/S3 in production.
    Currently uses local disk (backend/static/) for development.
    """
    
    @staticmethod
    def save_file(file_content: bytes, destination_path: str) -> str:
        """
        Saves a file and returns its access URL/path.
        In local dev, destination_path should be relative to the backend root (e.g. static/certs/file.pdf).
        """
        os.makedirs(os.path.dirname(destination_path), exist_ok=True)
        with open(destination_path, "wb") as f:
            f.write(file_content)
            
        # Return the URL path
        return f"/{destination_path}"
        
    @staticmethod
    def delete_file(file_path: str):
        """
        Deletes a file if it exists.
        file_path is the relative path (e.g. /static/certs/file.pdf)
        """
        # Remove leading slash if present
        if file_path.startswith('/'):
            file_path = file_path[1:]
            
        if os.path.exists(file_path):
            os.remove(file_path)

storage = StorageManager()

