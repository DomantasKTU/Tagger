from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class PostTagCreate(BaseModel):
    tag_id: int = Field(gt=0)


class PostTagUpdate(BaseModel):
    post_id: int = Field(gt=0)
    tag_id: int = Field(gt=0)


class PostTagRead(BaseModel):
    post_id: int
    tag_id: int