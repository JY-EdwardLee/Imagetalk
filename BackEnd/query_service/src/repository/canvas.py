from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends
from db.connection import get_db
from model.canvas import CanvasRoom


class CanvasRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_canvas_by_canvas_id(self, canvas_id: int) -> CanvasRoom:
       return self.session.scalar(select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id))

