from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.media import MediaFile


class MediaRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_media_by_media_id(self, media_id: int) -> MediaFile:
        return self.session.scalar(select(MediaFile).where(MediaFile.media_id == media_id))

    def get_medias_by_project_id(self, project_id: int) -> List[MediaFile]:
        stmt = select(MediaFile).where(MediaFile.project_id == project_id).order_by(MediaFile.created_at.desc())
        return list(self.session.scalars(stmt).all())

    def get_medias_by_user_id(self, user_id: int) -> List[MediaFile]:
        stmt = select(MediaFile).where(MediaFile.uploader_id == user_id).order_by(MediaFile.created_at.desc())
        return list(self.session.scalars(stmt).all())