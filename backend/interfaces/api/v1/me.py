from fastapi import APIRouter, Depends

from infrastructure.database.models import User as UserModel
from interfaces.api.deps import get_current_user
from interfaces.schemas.generated import User

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(get_current_user)])


def _to_user_response(user: UserModel) -> User:
    return User(id=user.id, name=user.name, email=user.email)


@router.get("/me", response_model=User)
def me(current_user: UserModel = Depends(get_current_user)) -> User:
    return _to_user_response(current_user)
