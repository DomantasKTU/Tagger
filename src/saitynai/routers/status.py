from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from .http_responses import (
    SERVER_ERROR,
    VALIDATION_ERROR,
)

router = APIRouter(
    prefix="",
    tags=["Status"],
)

@router.get(
    "/status",
    status_code=status.HTTP_200_OK,
    responses={**VALIDATION_ERROR, **SERVER_ERROR},
)
def get_server_status():
    return {"message": "We are alive and doing well!"}
    