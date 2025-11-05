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