from fastapi import HTTPException, APIRouter, Depends

from repository.message import MessageRepository
from schema.response import MessageResponse

router = APIRouter(prefix="/messages")

@router.get("/{message_id}")
async def get_message_handler(
        message_id: int,
        message_repo: MessageRepository = Depends(MessageRepository),
) -> MessageResponse:
    message = await message_repo.get_message_user_media_by_message_id(message_id)
    if message:
        return MessageResponse.model_validate(message)
    raise HTTPException(status_code=404, detail="Message Not Found")