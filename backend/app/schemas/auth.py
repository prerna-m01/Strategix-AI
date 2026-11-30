from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    # Plain bounded string rather than EmailStr: login only looks the
    # account up, and email-validator rejects special-use domains such
    # as `.local` (used by the local development account), which made
    # those accounts impossible to sign in with (HTTP 422).
    email: str = Field(min_length=3, max_length=255, pattern=r"^\S+@\S+$")
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
