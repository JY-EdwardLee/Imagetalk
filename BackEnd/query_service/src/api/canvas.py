import time

from fastapi import APIRouter, Depends, HTTPException

from repository.canvas import CanvasRepository
from schema.response import CanvasRoomWithLayersResponse, CanvasRoomResponse

router = APIRouter(prefix="/canvas")


@router.get("/{canvas_id}")
async def get_canvas_room_handler(
        canvas_id: int,
        canvas_repo: CanvasRepository = Depends(CanvasRepository),
) -> CanvasRoomResponse:
    canvas = await canvas_repo.get_canvas_by_canvas_id(canvas_id)
    if canvas:
        return CanvasRoomResponse.model_validate(canvas)
    raise HTTPException(status_code=404, detail="Canvas Not Found")


@router.get("/{canvas_id}/layers")
async def get_canvas_layers_handler(
        canvas_id: int,
        canvas_repo: CanvasRepository = Depends(CanvasRepository),
) -> CanvasRoomWithLayersResponse:
    start = time.time()

    canvas = await canvas_repo.get_canvas_all_by_canvas_id(canvas_id)
    if canvas:
        result = CanvasRoomWithLayersResponse.model_validate({
            "canvas_id": canvas_id,
            "file_url": canvas.file_url,
            "layers": canvas.layers,
        })
        end = time.time()
        print(f"실행 시간: {end - start:.4f}초")
        return result

    raise HTTPException(status_code=404, detail="Canvas Not Found")