from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.friend import Friend
from schema.response import FriendResponse


class FriendRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_friend_by_friend_id(self, friend_id: int) -> FriendResponse:
        return self.session.scalar(select(Friend).where(Friend.friend_id == friend_id))