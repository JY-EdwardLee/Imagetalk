from fastapi import HTTPException, APIRouter, Depends

from model.user import User
from repository.user import UserRepository
from schema.response import UserResponse, UserWithFriendsResponse, UserProjectsResponse, UserSchedulesResponse

router = APIRouter(prefix="/users")


'''
    user_id에 해당하는 User 정보를 반환하는 API
    User가 존재할 경우 200
    User가 존재하지 않을 경우 404 반환
'''
@router.get("/{user_id}", status_code=200)
def get_user_handler(
    user_id: int,
    user_repo: UserRepository = Depends(UserRepository),
) -> UserResponse:
    user: User | None = user_repo.get_user_by_id(user_id=user_id)
    if user:
        return UserResponse.model_validate(user)
    raise HTTPException(status_code=404, detail="User Not Found")

@router.get("/{user_id}/with-friends", status_code=200)
def get_user_with_friends_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserWithFriendsResponse:
    user: User | None = user_repo.get_user_by_id(user_id=user_id)
    if user:
        return UserWithFriendsResponse.model_validate(user)
    raise HTTPException(status_code=404, detail="User Not Found")

@router.get("/{user_id}/projects", status_code=200)
def get_user_projects_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserProjectsResponse:
    user: User | None = user_repo.get_user_by_id(user_id=user_id)
    if user:
        return UserProjectsResponse.model_validate(user)
    raise HTTPException(status_code=404, detail="User Not Found")


@router.get("/{user_id}/schedules", status_code=200)
def get_user_schedules_handler(
        user_id: int,
        user_repo: UserRepository = Depends(UserRepository),
) -> UserSchedulesResponse:
    user: User | None = user_repo.get_user_by_id(user_id=user_id)
    if user:
        return UserSchedulesResponse.model_validate(user)
    raise HTTPException(status_code=404, detail="User Not Found")
