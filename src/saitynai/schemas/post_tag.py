from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class PostTagCreate(BaseModel):
    tag_id: int = Field(gt=0)


class PostTagUpdate(BaseModel):
    post_id: int = Field(gt=0)
    tag_id: int = Field(gt=0)


class PostTagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    post_id: int
    tag_id: int
    created_at: datetime = Field(validation_alias="created_ad")