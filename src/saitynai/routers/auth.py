from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..config import settings
from ..models.models import RefreshToken, User
from ..schemas.user import (
    AuthSession,
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserRead,
)
from ..services.auth import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from .http_responses import (
    CONFLICT_ERROR,
    SERVER_ERROR,
    UNAUTHORIZED_ERROR,
    VALIDATION_ERROR,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)
ACCESS_COOKIE_NAME = "access_token"
REFRESH_COOKIE_NAME = "refresh_token"
ACCESS_COOKIE_PATH = "/"
REFRESH_COOKIE_PATH = "/api/auth"


def _set_access_cookie(response: Response, token: str, expires_at: datetime) -> None:
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        samesite="lax",
        expires=expires_at,
        path=ACCESS_COOKIE_PATH,
    )


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        samesite="lax",
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=REFRESH_COOKIE_PATH,
    )


def get_authenticated_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> tuple[User, dict]:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None and access_token is None:
        raise unauthorized

    token = credentials.credentials if credentials else access_token

    try:
        claims = decode_access_token(token)
        user_id = int(claims["sub"])
        if user_id <= 0:
            raise unauthorized
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError, RuntimeError):
        raise unauthorized

    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user, claims


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def register(data: UserCreate, db: Session = Depends(get_db)):
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        role="user",
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username is already registered") from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not register user") from error
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={**UNAUTHORIZED_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == data.username))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token, expires_at = create_access_token(user.id, user.role)
    refresh_token, refresh_token_hash, refresh_expires_at = create_refresh_token()
    db.add(
        RefreshToken(
            token_hash=refresh_token_hash,
            user_id=user.id,
            expires_at=refresh_expires_at,
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not log in") from error
    _set_refresh_cookie(response, refresh_token)
    _set_access_cookie(response, access_token, expires_at)
    expires_in = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={**UNAUTHORIZED_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: Session = Depends(get_db),
):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
    )
    if refresh_token is None:
        raise unauthorized

    token_hash = hash_refresh_token(refresh_token)
    now = datetime.now(timezone.utc)
    user_id = db.execute(
        delete(RefreshToken)
        .where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.expires_at > now,
        )
        .returning(RefreshToken.user_id)
    ).scalar_one_or_none()
    if user_id is None:
        db.rollback()
        raise unauthorized

    user = db.get(User, user_id)
    if user is None:
        db.rollback()
        raise unauthorized

    access_token, access_expires_at = create_access_token(user.id, user.role)
    refresh_token, refresh_token_hash, refresh_expires_at = create_refresh_token()
    db.add(
        RefreshToken(
            token_hash=refresh_token_hash,
            user_id=user.id,
            expires_at=refresh_expires_at,
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not refresh session") from error

    _set_refresh_cookie(response, refresh_token)
    _set_access_cookie(response, access_token, access_expires_at)
    expires_in = int((access_expires_at - datetime.now(timezone.utc)).total_seconds())
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**UNAUTHORIZED_ERROR, **VALIDATION_ERROR, **SERVER_ERROR},
)
def logout(
    response: Response,
    authenticated: tuple[User, dict] = Depends(get_authenticated_session),
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: Session = Depends(get_db),
):
    user, _ = authenticated
    if refresh_token is not None:
        db.execute(
            delete(RefreshToken).where(
                RefreshToken.token_hash == hash_refresh_token(refresh_token),
                RefreshToken.user_id == user.id,
            )
        )
        db.commit()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path=ACCESS_COOKIE_PATH,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/session",
    response_model=AuthSession,
    responses={**UNAUTHORIZED_ERROR, **SERVER_ERROR},
)
def session(authenticated: tuple[User, dict] = Depends(get_authenticated_session)):
    user, claims = authenticated
    expires_in = max(0, int(claims["exp"] - datetime.now(timezone.utc).timestamp()))
    user_data = UserRead.model_validate(user).model_dump()
    return AuthSession(**user_data, expires_in=expires_in)