from datetime import datetime
from operator import or_, and_
from typing import Any, List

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

    def get_messages_by_project_id_and_cursor(self, cursor_message_id: int, cursor_created_at: datetime, project_id: int, limit: int) -> List[Message]:
        stmt = (
            select(Message)
            .filter(Message.project_id == project_id,
                or_(Message.created_at < cursor_created_at,
                    and_(Message.created_at == cursor_created_at,
                        Message.message_id < cursor_message_id)
                )
            )
            .order_by(Message.created_at.desc(), Message.message_id.desc()).limit(limit)
        )

        results = list(self.session.scalars(stmt).all())
        results.reverse()

        return results

    def get_messages_by_project_id_init(self, project_id: int, limit:int) -> List[Message]:
        stmt = (select(Message).filter(Message.project_id == project_id).
                                      order_by(Message.created_at.desc(), Message.message_id.desc()).limit(limit))

        results = list(self.session.scalars(stmt).all())
        results.reverse()

        return results




