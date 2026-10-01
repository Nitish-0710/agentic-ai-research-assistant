from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import get_auth_service
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Authenticate user credentials and return a signed JWT access token per Phase 10.1.

    Returns HTTP 401 on authentication failure without revealing specific field mismatch.
    """
    user = auth_service.authenticate_user(
        email=payload.email,
        password=payload.password,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth_service.create_token_for_user(user)
    return TokenResponse(access_token=token, token_type="bearer")
