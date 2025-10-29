from fastapi import Form
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from uuid import UUID

# Produce Message Schema (Kafka로 전송할 메시지)
class ProduceMessage(BaseModel):
    project_id : int = Field(description="project id")
    user_id : int = Field(description="uploader id")
    name : str = Field(description="media type")
    description : str = Field(description="media description")
    start_date : Optional[datetime] = Field(default=None, description="media start at")
    end_date : Optional[datetime] = Field(default=None, description="media end at")
    created_at : Optional[datetime] = Field(default=None, description="media created at")
    updated_at : Optional[datetime] = Field(default=None, description="media updated at")

# request Schema (메타데이터만)
class RequestMessage(BaseModel):
    project_id : int
    name : str
    description : str
    start_date : Optional[datetime] = Field(default=None, description="media start at")
    end_date : Optional[datetime] = Field(default=None, description="media end at")
    user_id : int
    
    @classmethod
    def as_form(
        cls,
        project_id: int = Form(..., description="project id"),
        name: str = Form(..., description="media name"),
        description: str = Form(..., description="media description"),
        start_date: Optional[datetime] = Form(default=None, description="media start at"),
        end_date: Optional[datetime] = Form(default=None, description="media end at"),
        user_id: int = Form(..., description="uploader id")
    ):
        return cls(
            project_id=project_id,
            name=name,
            description=description,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id,
        )

# response Schema
class ResponseMessage(BaseModel):
    message : str = Field(description="response message")