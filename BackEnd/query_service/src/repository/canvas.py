from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends
from db.connection import get_db
from model.canvas import CanvasRoom, CanvasLayer, CanvasLayerComment, CanvasCommentThread



class CanvasRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_canvas_by_canvas_id(self, canvas_id: int) -> CanvasRoom | None:
       return await self.session.scalar(select(CanvasRoom).where(CanvasRoom.canvas_id == canvas_id))

    async def get_canvas_all_by_canvas_id(self, canvas_id: int) -> CanvasRoom | None:
        stmt = (
            select(CanvasRoom)
            .where(CanvasRoom.canvas_id == canvas_id)
            .options(selectinload(CanvasRoom.layers)
                     .selectinload(CanvasLayer.objects),
                     selectinload(CanvasRoom.layers)
                     .selectinload(CanvasLayer.comments)
                     .selectinload(CanvasLayerComment.threads)
                     .selectinload(CanvasCommentThread.user))
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()
