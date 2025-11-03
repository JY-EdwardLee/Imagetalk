from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import Depends

from db.connection import get_db
from model.project import Project


class ProjectRepository:
    def __init__(self, session: Session = Depends(get_db)):
        self.session = session

    def get_project_by_project_id(self, project_id: int) -> Project:
        return self.session.scalar(select(Project).where(Project.project_id == project_id))