from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.user import User


class UserRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_user_by_id(self, user_id: int) -> User:
        return self.session.scalar(select(User).where(User.user_id == user_id))
