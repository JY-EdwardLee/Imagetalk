from fastapi import APIRouter, HTTPException, Depends

from repository.friend import FriendRepository
from schema.response import FriendResponse

router = APIRouter(prefix="/friends")


@router.get("/{friend_id}")
async def get_friend_handler(
        friend_id: int,
        friend_repo: FriendRepository = Depends(FriendRepository),
) -> FriendResponse:
    friend = await friend_repo.get_friend_by_friend_id(friend_id)
    if friend:
        return FriendResponse.model_validate(friend)
    raise HTTPException(status_code=404, detail="Friend Not Found")



