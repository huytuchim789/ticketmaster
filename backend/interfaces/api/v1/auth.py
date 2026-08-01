from fastapi import APIRouter, Depends, status

from application.use_cases.users import LoginUser, RegisterUser
from infrastructure.database.models import User as UserModel
from infrastructure.database.repository.user_repository import UserRepository
from interfaces.api.deps import get_user_repo
from interfaces.schemas.generated import AuthResponse, LoginRequest, RegisterRequest, User

router = APIRouter(prefix="/auth", tags=["auth"])


def _to_user_response(user: UserModel) -> User:
    return User(id=user.id, name=user.name, email=user.email)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    repo: UserRepository = Depends(get_user_repo),
) -> AuthResponse:
    token, user = RegisterUser().execute(repo, body.name, body.email, body.password)
    return AuthResponse(token=token, user=_to_user_response(user))


@router.post("/login", response_model=AuthResponse)
def login(
    body: LoginRequest,
    repo: UserRepository = Depends(get_user_repo),
) -> AuthResponse:
    token, user = LoginUser().execute(repo, body.email, body.password)
    return AuthResponse(token=token, user=_to_user_response(user))
