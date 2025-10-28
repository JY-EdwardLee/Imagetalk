"""
Schema 패키지
"""

from schema.request import (
    LoginRequest, 
    GoogleCallbackRequest,
    SearchUserByEmailRequest,
    AddFriendRequest,
    AcceptFriendRequest
)
from schema.response import (
    UserResponse, 
    LoginResponse,
    SearchUserResponse,
    FriendRequestResponse,
    FriendRequestListResponse,
    FriendResponse,
    FriendListResponse,
    MessageResponse
)

__all__ = [
    "LoginRequest",
    "GoogleCallbackRequest",
    "SearchUserByEmailRequest",
    "AddFriendRequest",
    "AcceptFriendRequest",
    "UserResponse",
    "LoginResponse",
    "SearchUserResponse",
    "FriendRequestResponse",
    "FriendRequestListResponse",
    "FriendResponse",
    "FriendListResponse",
    "MessageResponse"
]

