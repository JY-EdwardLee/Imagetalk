from pydantic import BaseModel, Field

class ProduceMessage(BaseModel):
    message : str = Field()