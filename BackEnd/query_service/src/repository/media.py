from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload
from fastapi import Depends

from db.connection import get_db
from model.canvas import CanvasRoom, CanvasLayer, CanvasLayerComment, CanvasCommentThread
from model.media import MediaFile


class MediaRepository:
    def __init__(self, session: AsyncSession = Depends(get_db)):
        self.session = session

    async def get_media_by_media_id(self, media_id: int) -> MediaFile:
        return await self.session.scalar(select(MediaFile).where(MediaFile.media_id == media_id))

    async def get_media_canvas_by_media_id(self, media_id: int) -> MediaFile:
        stmt = (
            select(MediaFile)
            .where(MediaFile.media_id == media_id)
            .options(
                # MediaFile → CanvasRoom
                selectinload(MediaFile.canvas)
                .selectinload(CanvasRoom.layers)
                .selectinload(CanvasLayer.objects),

                # MediaFile → CanvasRoom → Layers → Comments
                selectinload(MediaFile.canvas)
                .selectinload(CanvasRoom.layers)
                .selectinload(CanvasLayer.comments)
                .selectinload(CanvasLayerComment.user),

                # MediaFile → CanvasRoom → Layers → Comments → Threads
                selectinload(MediaFile.canvas)
                .selectinload(CanvasRoom.layers)
                .selectinload(CanvasLayer.comments)
                .selectinload(CanvasLayerComment.threads)
                .selectinload(CanvasCommentThread.user),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().unique().first()

    async def get_medias_by_project_id(self, project_id: int) -> List[MediaFile]:
        stmt = select(MediaFile).options(selectinload(MediaFile.canvas)).where(MediaFile.project_id == project_id).order_by(MediaFile.created_at.desc())
        result = await self.session.execute(stmt)
                          # scalars는 row에서 첫 번째 컬럼만 추출하는데 row 전체가 MediaFile 객체이므로 객체가 하나씩 뽑힌다.
                          # all은 전체 row를 리스트로 반환한다.
                          # List의 super 타입인 Sequence[MediaFile]을 반환하기 때문에 list로 형변환해줌.
        return list(result.scalars().all())

    async def get_medias_by_user_id(self, user_id: int) -> List[MediaFile]:
        stmt = select(MediaFile).where(MediaFile.uploader_id == user_id).order_by(MediaFile.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())