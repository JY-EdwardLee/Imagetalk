from fastapi import HTTPException, APIRouter, Depends

from repository.media import MediaRepository
from schema.response import MediaFileResponse, MediaFileWithCanvasRoomResponse, CanvasRoomWithLayersResponse, \
    MediaWithCanvasResponse

router = APIRouter(prefix="/medias")


@router.get("/{media_id}")
async def get_media_handler(
        media_id: int,
        media_repo: MediaRepository = Depends(MediaRepository)
) -> MediaFileResponse:
    media = await media_repo.get_media_by_media_id(media_id)
    if media:
        return MediaFileResponse.model_validate(media)
    raise HTTPException(status_code=404, detail="Media Not Found")

@router.get("/{media_id}/canvas")
async def get_media_layers_handler(
        media_id: int,
        media_repo: MediaRepository = Depends(MediaRepository),
) -> MediaWithCanvasResponse:
    media = await media_repo.get_media_canvas_by_media_id(media_id)
    if media:
        return MediaWithCanvasResponse.model_validate(media)
    raise HTTPException(status_code=404, detail="Media Not Found")
