from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.auth.jwt import create_access_token
from backend.app.config.settings import settings
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.auth import (
    CurrentUserResponse,
    LoginRequest,
    TokenResponse,
)
from backend.app.services.user_service import UserService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Checks the credentials and starts a session: an HttpOnly,
    SameSite=Strict cookie for the browser app (scripts cannot read it),
    plus the token in the body for API clients that send a Bearer header."""
    service = UserService(db)

    user = service.authenticate_user(
        request.email,
        request.password,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        {
            "sub": user.email,
        }
    )

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/api",
    )

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    """Ends the browser session by clearing the cookie."""
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/api",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
    )


@router.get(
    "/me",
    response_model=CurrentUserResponse,
)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    return current_user
