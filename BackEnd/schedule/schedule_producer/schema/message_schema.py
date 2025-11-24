from fastapi import Form
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

# Produce Message Schema (Kafka로 전송할 메시지)
class ProduceMessage(BaseModel):
    project_id : Optional[int] = Field(default=None, description="project id")
    user_id : int = Field(description="uploader id")
    name : str = Field(description="media type")
    description : str = Field(description="media description")
    color : str = Field(description="media color")
    attendees : Optional[List[int]] = Field(default=None, description="schedule attendees")
    start_date : Optional[datetime] = Field(default=None, description="media start at")
    end_date : Optional[datetime] = Field(default=None, description="media end at")
    created_at : Optional[datetime] = Field(default=None, description="media created at")
    updated_at : Optional[datetime] = Field(default=None, description="media updated at")
    action : str = Field(default="create", description="action type")

# request Schema (메타데이터만)
class RequestMessage(BaseModel):
    project_id : Optional[int] = Field(default=None, description="project id")
    name : str
    description : str
    color : str
    start_date : Optional[datetime] = Field(default=None, description="schedule start at")
    end_date : Optional[datetime] = Field(default=None, description="schedule end at")
    user_id : int
    attendees : Optional[List[int]] = Field(default=None, description="schedule attendees")
    
    @classmethod
    def as_form(
        cls,
        project_id: Optional[int] = Form(default=None, description="project id"),
        name: str = Form(..., description="schedule name"),
        description: str = Form(..., description="schedule description"),
        color : str = Form(..., description="schedule color"),
        start_date: Optional[datetime] = Form(default=None, description="schedule start at"),
        end_date: Optional[datetime] = Form(default=None, description="schedule end at"),
        user_id: int = Form(..., description="uploader id"),
        attendees: Optional[List[int]] = Form(default=None, description="schedule attendees")
    ):
        return cls(
            project_id=project_id,
            name=name,
            description=description,
            color=color,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            attendees=attendees,
        )

# Update request Schema (수정용 - schedule_id 포함)
class UpdateRequestMessage(BaseModel):
    schedule_id : int = Field(description="schedule id to update")
    project_id : Optional[int] = Field(default=None, description="project id")
    name : str
    description : str
    color : str
    start_date : Optional[datetime] = Field(default=None, description="schedule start at")
    end_date : Optional[datetime] = Field(default=None, description="schedule end at")
    user_id : int
    attendees : Optional[List[int]] = Field(default=None, description="schedule attendees")    
    @classmethod
    def as_form(
        cls,
        schedule_id: int = Form(..., description="schedule id to update"),
        project_id: Optional[int] = Form(default=None, description="project id"),
        name: str = Form(..., description="schedule name"),
        description: str = Form(..., description="schedule description"),
        color : str = Form(..., description="schedule color"),
        start_date: Optional[datetime] = Form(default=None, description="schedule start at"),
        end_date: Optional[datetime] = Form(default=None, description="schedule end at"),
        user_id: int = Form(..., description="uploader id"),
        attendees: Optional[List[int]] = Form(default=None, description="schedule attendees")
    ):
        return cls(
            schedule_id=schedule_id,
            project_id=project_id,
            name=name,
            description=description,
            color=color,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
            attendees=attendees,
        )

# Update Produce Message Schema (Kafka로 전송할 수정 메시지)
class UpdateProduceMessage(BaseModel):
    schedule_id : int = Field(description="schedule id to update")
    project_id : Optional[int] = Field(default=None, description="project id")
    user_id : int = Field(description="uploader id")
    name : str = Field(description="schedule name")
    description : str = Field(description="schedule description")
    color : str = Field(description="schedule color")
    start_date : Optional[datetime] = Field(default=None, description="schedule start at")
    end_date : Optional[datetime] = Field(default=None, description="schedule end at")
    updated_at : Optional[datetime] = Field(default=None, description="schedule updated at")
    action : str = Field(default="update", description="action type")
    attendees : Optional[List[int]] = Field(default=None, description="schedule attendees")

# Delete Produce Message Schema (Kafka로 전송할 삭제 메시지)
class DeleteProduceMessage(BaseModel):
    schedule_id : int = Field(description="schedule id to delete")
    action : str = Field(default="delete", description="action type")
# response Schema
class ResponseMessage(BaseModel):
    message : str = Field(description="response message")