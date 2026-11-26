from pydantic import AliasPath, BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Literal

class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    is_public: bool = False


class CollectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    owner_username: str = Field(validation_alias=AliasPath("user", "username"))
    name: str
    description: str | None
    is_public: bool
    created_at: datetime

class CollectionUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    is_public: bool = False

def collection_links(collection_id: int) -> dict:
    base = f"/collections/{collection_id}"

    return {
        "self": {
            "href": base,
            "method": "GET",
        },
        "collections": {
            "href": "/collections",
            "method": "GET",
        },
        "posts": {
            "href": f"{base}/posts",
            "method": "GET",
        },
        "update": {
            "href": base,
            "method": "PATCH",
        },
        "delete": {
            "href": base,
            "method": "DELETE",
        },
    }