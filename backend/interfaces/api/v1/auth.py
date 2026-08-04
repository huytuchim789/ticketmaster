from fastapi import APIRouter, Depends, status

from application.services.auth_service import LoginUser, RegisterUser
from domain.interfaces.repositories.user_repository import UserRepository
from interfaces.api.deps import get_user_repo
from interfaces.api.mappers import to_user_response
from interfaces.schemas.generated import AuthResponse, LoginRequest, RegisterRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    repo: UserRepository = Depends(get_user_repo),
) -> AuthResponse:
    token, user = RegisterUser().execute(repo, body.name, body.email, body.password)
    return AuthResponse(token=token, user=to_user_response(user))


@router.post("/login", response_model=AuthResponse)
def login(
    body: LoginRequest,
    repo: UserRepository = Depends(get_user_repo),
) -> AuthResponse:
    token, user = LoginUser().execute(repo, body.email, body.password)
    return AuthResponse(token=token, user=to_user_response(user))
