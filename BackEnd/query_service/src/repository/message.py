from typing import Any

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

    def get_last_message_by_message_project_id(self, project_id: int) -> Message | None:
        return self.session.query(Message).filter(Message.project_id == project_id).order_by(Message.created_at.desc()).limit(1).first()