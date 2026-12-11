from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import get_auth_service, get_current_user
from app.models.user import UserModel
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    SetupRequest,
    SetupStatus,
    TokenResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/setup", response_model=SetupStatus)
def setup_status(
    auth_service: AuthService = Depends(get_auth_service),
) -> SetupStatus:
    """Say whether this installation still needs its first account."""
    return SetupStatus(needs_account=not auth_service.has_users())


@router.post("/setup", response_model=TokenResponse, status_code=201)
def create_first_account(
    payload: SetupRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Create the first account. Refused once any account exists."""
    if auth_service.has_users():
        raise HTTPException(status.HTTP_409_CONFLICT, "An account already exists.")
    user = auth_service.register_user(payload.email, payload.password)
    return TokenResponse(
        access_token=auth_service.create_token_for_user(user), token_type="bearer"
    )


@router.post("/password", status_code=204)
def change_password(
    payload: PasswordChangeRequest,
    current_user: UserModel = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    if not auth_service.change_password(
        current_user.email, payload.current_password, payload.new_password
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is wrong.")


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
