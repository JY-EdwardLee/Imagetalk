from fastapi import HTTPException, APIRouter, Depends

from repository.media import MediaRepository
from schema.response import MediaFileResponse, MediaFileWithCanvasRoomResponse

router = APIRouter(prefix="/medias")


@router.get("/{media_id}")
def get_media_handler(
        media_id: int,
        media_repo: MediaRepository = Depends(MediaRepository)
) -> MediaFileResponse:
    media = media_repo.get_media_by_media_id(media_id)
    if media:
        return MediaFileResponse.model_validate(media)
    raise HTTPException(status_code=404, detail="Media Not Found")

@router.get("/{media_id}/canvas_room")
def get_media_layers_handler(
        media_id: int,
        media_repo: MediaRepository = Depends(MediaRepository),
):
    media = media_repo.get_media_by_media_id(media_id)
    if media:
        return MediaFileWithCanvasRoomResponse.model_validate(media)
    raise HTTPException(status_code=404, detail="Media Not Found")
