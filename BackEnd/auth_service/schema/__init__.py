"""
Schema 패키지
"""

from schema.request import (
    LoginRequest, 
    GoogleCallbackRequest,
    KakaoCallbackRequest,
    SearchUserByEmailRequest,
    AddFriendRequest,
    AcceptFriendRequest,
    RefreshTokenRequest
)
from schema.response import (
    UserResponse, 
    LoginResponse,
    TokenRefreshResponse,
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
    "KakaoCallbackRequest",
    "SearchUserByEmailRequest",
    "AddFriendRequest",
    "AcceptFriendRequest",
    "RefreshTokenRequest",
    "UserResponse",
    "LoginResponse",
    "TokenRefreshResponse",
    "SearchUserResponse",
    "FriendRequestResponse",
    "FriendRequestListResponse",
    "FriendResponse",
    "FriendListResponse",
    "MessageResponse"
]

