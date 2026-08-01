from dataclasses import dataclass

from sqlalchemy.orm import Session

from infrastructure.database.models import User as UserModel


@dataclass
class UserRepository:
    db: Session

    def find_by_email(self, email: str) -> UserModel | None:
        return self.db.query(UserModel).filter(UserModel.email == email).first()

    def find_by_id(self, user_id: str) -> UserModel | None:
        return self.db.query(UserModel).filter(UserModel.id == user_id).first()

    def save(self, user: UserModel) -> UserModel:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
