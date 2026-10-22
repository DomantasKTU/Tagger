from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class PostCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = None

class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    collection_id: int
    title: str | None
    description: str | None
    image_path: str
    created_at: datetime
    updated_at: datetime
