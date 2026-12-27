from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.auth.jwt import verify_token
from backend.app.config.settings import settings
from backend.app.database.session import get_db
from backend.app.models.user import User


# Only this role can create, change or delete records. Every other role
# (e.g. "Analyst", or "Viewer" for the public demo login) can read
# everything and use the assistants. The check is part of
# get_current_user, so a new write endpoint is admin-only by default.
ADMIN_ROLE = "Admin"
READ_ONLY_ROLE = "Viewer"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# POST endpoints that only read data (questions and estimates).
_READ_ONLY_POST_PREFIXES = ("/api/v1/ai/", "/api/v1/ml/campaign-revenue/estimate")


def _is_read_only(request: Request) -> bool:
    if request.method in _SAFE_METHODS:
        return True
    return request.method == "POST" and request.url.path.startswith(_READ_ONLY_POST_PREFIXES)


# Optional: browsers authenticate with the session cookie instead.
security = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
):
    """The signed-in user, from a Bearer token (API clients, scripts) or
    the HttpOnly session cookie (the browser app)."""
    token = (
        credentials.credentials
        if credentials is not None
        else request.cookies.get(settings.SESSION_COOKIE_NAME)
    )
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    email = payload.get("sub")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    if user.role != ADMIN_ROLE and not _is_read_only(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account can view data but not change it.",
        )

    return user