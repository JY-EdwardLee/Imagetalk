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
    RefreshTokenRequest,
    SetupEmailRequest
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
    MessageResponse,
    SetupEmailResponse
)

__all__ = [
    "LoginRequest",
    "GoogleCallbackRequest",
    "KakaoCallbackRequest",
    "SearchUserByEmailRequest",
    "AddFriendRequest",
    "AcceptFriendRequest",
    "RefreshTokenRequest",
    "SetupEmailRequest",
    "UserResponse",
    "LoginResponse",
    "TokenRefreshResponse",
    "SearchUserResponse",
    "FriendRequestResponse",
    "FriendRequestListResponse",
    "FriendResponse",
    "FriendListResponse",
    "MessageResponse",
    "SetupEmailResponse"
]

