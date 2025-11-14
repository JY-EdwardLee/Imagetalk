from fastapi import Depends

from repository import BookmarkRepository


async def delete_bookmarks_by_user_id(
        user_id: int,
        bookmark_repo: BookmarkRepository = Depends(BookmarkRepository),
) -> None:
    await bookmark_repo.delete_bookmarks_by_user_id(user_id=user_id)