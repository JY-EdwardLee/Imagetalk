"""
Schema 패키지
"""

from schema.request import (
    LoginRequest, 
    GoogleCallbackRequest,
    KakaoCallbackRequest,
    NaverCallbackRequest,
    SearchUserByEmailRequest,
    AddFriendRequest,
    AcceptFriendRequest,
    RejectFriendRequest,
    CancelFriendRequest,
    RefreshTokenRequest,
    SetupEmailRequest,
    UpdateUserRequest,
    VerifyTokenRequest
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
    SetupEmailResponse,
    VerifyTokenResponse,
    NotificationResponse,
    NotificationListResponse
)

__all__ = [
    "LoginRequest",
    "GoogleCallbackRequest",
    "KakaoCallbackRequest",
    "NaverCallbackRequest",
    "SearchUserByEmailRequest",
    "AddFriendRequest",
    "AcceptFriendRequest",
    "RejectFriendRequest",
    "CancelFriendRequest",
    "RefreshTokenRequest",
    "SetupEmailRequest",
    "UpdateUserRequest",
    "VerifyTokenRequest",
    "UserResponse",
    "LoginResponse",
    "TokenRefreshResponse",
    "SearchUserResponse",
    "FriendRequestResponse",
    "FriendRequestListResponse",
    "FriendResponse",
    "FriendListResponse",
    "MessageResponse",
    "SetupEmailResponse",
    "VerifyTokenResponse",
    "NotificationResponse",
    "NotificationListResponse"
]

