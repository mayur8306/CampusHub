from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from services.file_storage import get_file
import io

router = APIRouter(tags=['files'])

@router.get('/api/files/{file_id}')
async def stream_file(file_id: str):
    grid_out = get_file(file_id)
    if not grid_out:
        raise HTTPException(status_code=404, detail="File not found")
        
    def iterfile():
        # Read in chunks
        while True:
            chunk = grid_out.read(1024 * 1024)  # 1MB chunk
            if not chunk:
                break
            yield chunk

    headers = {}
    if grid_out.filename:
        headers["Content-Disposition"] = f'inline; filename="{grid_out.filename}"'

    return StreamingResponse(
        iterfile(),
        media_type=grid_out.content_type or 'application/octet-stream',
        headers=headers
    )
