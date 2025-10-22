"""
Kafka Producer 모듈
카프카로 메시지를 발행하는 producer들을 관리합니다.
"""

from .friend_producer import FriendRequestProducer

__all__ = ["FriendRequestProducer"]

