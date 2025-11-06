from fastapi import APIRouter, Depends, HTTPException

from repository.canvas import CanvasRepository
from schema.response import CanvasRoomWithLayersResponse, CanvasRoomResponse

router = APIRouter(prefix="/canvas")


@router.get("/{canvas_id}")
def get_canvas_room_handler(
        canvas_id: int,
        canvas_repo: CanvasRepository = Depends(CanvasRepository),
) -> CanvasRoomResponse:
    canvas = canvas_repo.get_canvas_by_canvas_id(canvas_id)
    if canvas:
        return CanvasRoomResponse.model_validate(canvas)
    raise HTTPException(status_code=404, detail="Canvas Not Found")


@router.get("/{canvas_id}/layers")
def get_canvas_layers_handler(
        canvas_id: int,
        canvas_repo: CanvasRepository = Depends(CanvasRepository),
) -> CanvasRoomWithLayersResponse:
    canvas = canvas_repo.get_canvas_by_canvas_id(canvas_id)
    if canvas:
        return CanvasRoomWithLayersResponse.model_validate({
            "canvas_id": canvas_id,
            "file_url": canvas.file_url,
            "layers": canvas.layers,
        })
    raise HTTPException(status_code=404, detail="Canvas Not Found")