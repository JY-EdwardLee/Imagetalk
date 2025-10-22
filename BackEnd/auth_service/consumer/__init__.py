"""
Kafka Consumer 모듈
카프카에서 메시지를 소비하는 consumer들을 관리합니다.
"""

from .friend_consumer import FriendRequestConsumer

__all__ = ["FriendRequestConsumer"]

