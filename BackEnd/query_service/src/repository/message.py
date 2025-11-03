from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.message import Message


class MessageRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_message_by_message_id(self, message_id: int) -> Message:
        return self.session.scalar(select(Message).where(Message.message_id == message_id))