from fastapi import APIRouter, Depends

from domain.entities import User as UserEntity
from web.api.deps import get_current_user
from web.api.mappers import to_user_response
from web.schemas.generated import User

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(get_current_user)])


@router.get("/me", response_model=User)
def me(current_user: UserEntity = Depends(get_current_user)) -> User:
    return to_user_response(current_user)
