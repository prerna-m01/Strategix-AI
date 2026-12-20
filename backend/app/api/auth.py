from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.auth.jwt import create_access_token
from backend.app.config.settings import settings
from backend.app.core.rate_limit import SlidingWindowLimiter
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

failed_logins_per_account = SlidingWindowLimiter(
    settings.LOGIN_MAX_FAILED_ATTEMPTS, settings.LOGIN_LOCKOUT_WINDOW_SECONDS
)
failed_logins_per_ip = SlidingWindowLimiter(
    settings.LOGIN_MAX_FAILED_PER_IP, settings.LOGIN_LOCKOUT_WINDOW_SECONDS
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    response: Response,
    http_request: Request,
    db: Session = Depends(get_db),
):
    """Checks the credentials and starts a session: an HttpOnly,
    SameSite=Strict cookie for the browser app (scripts cannot read it),
    plus the token in the body for API clients that send a Bearer header.

    Too many failed attempts answer 429 until the window passes, even
    with the right password."""
    ip = http_request.client.host if http_request.client else "unknown"
    account_key = f"{ip}|{request.email.strip().lower()}"
    wait = max(
        failed_logins_per_account.retry_after(account_key),
        failed_logins_per_ip.retry_after(ip),
    )
    if wait:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Try again later.",
            headers={"Retry-After": str(wait)},
        )

    service = UserService(db)

    user = service.authenticate_user(
        request.email,
        request.password,
    )

    if not user:
        failed_logins_per_account.record(account_key)
        failed_logins_per_ip.record(ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    failed_logins_per_account.clear(account_key)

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
