from pydantic import BaseModel, Field

# request Schema
class ProduceMessage(BaseModel):
    message : str = Field(description="전송할 메시지 내용")

# response Schema
class ProduceMessageResponse(BaseModel):
    message : str = Field()