from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    """Schema for login request - matches API contract."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Schema for token response - matches API contract."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request."""
    refresh_token: str
