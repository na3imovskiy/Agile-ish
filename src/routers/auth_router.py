from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Annotated
from pwdlib import PasswordHash

from database import get_session
from schemas import UserResponse, UserCreate
from models import User

auth_router = APIRouter(prefix='/auth', tags=['Auth'])

password_hash = PasswordHash.recommended()

@auth_router.post('/register', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    session: Annotated[Session, Depends(get_session)],
    user_data: UserCreate
):
    statement = select(User).where(User.email == user_data.email)
    result = session.execute(statement)

    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='email is already registered')

    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=password_hash.hash(user_data.password)
    )

    session.add(user)
    session.commit()

    return user