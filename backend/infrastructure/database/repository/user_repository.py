from dataclasses import dataclass

from sqlalchemy.orm import Session

from domain.entities import User
from infrastructure.database.mappers import user_to_domain
from infrastructure.database.models import User as UserModel


@dataclass
class UserRepository:
    db: Session

    def find_by_email(self, email: str) -> User | None:
        user = self.db.query(UserModel).filter(UserModel.email == email).first()
        return user_to_domain(user) if user is not None else None

    def find_by_id(self, user_id: str) -> User | None:
        user = self.db.get(UserModel, user_id)
        return user_to_domain(user) if user is not None else None

    def save(self, user: User) -> User:
        model = self.db.get(UserModel, user.id)
        if model is None:
            model = UserModel(id=user.id)
            self.db.add(model)
        model.email = user.email
        model.name = user.name
        model.password_hash = user.password_hash
        self.db.commit()
        self.db.refresh(model)
        return user_to_domain(model)
