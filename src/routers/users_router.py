from fastapi import APIRouter, Depends, HTTPException, status, Header
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select

from models import User, UserRoles
from schemas import UserCreate, UserResponse, UserPatch, UserPut
from database import get_session
from security import hashed, require_csrf
from routers.auth_router import get_current_user

users_router = APIRouter(
    tags=['Users']
)

@users_router.get('/users/', response_model=list[UserResponse])
def get_users(
    session: Annotated[Session, Depends(get_session)]
):
    statement = select(User)
    result = session.execute(statement)

    users = result.scalars().all()
    return users

@users_router.get('/users/{user_id}', response_model=UserResponse)
def get_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int
):
    statement = select(User).where(User.id == user_id)
    result = session.execute(statement)

    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    return user

@users_router.post('/users/', response_model=UserResponse)
def post_user(
    session: Annotated[Session, Depends(get_session)],
    user_data: UserCreate
):
    user = User(
        name = user_data.name,
        email = user_data.email,
        hashed_password = f"{user_data.password}+_hashed"
    )
    session.add(user)
    session.commit()

    return user

@users_router.put('/users/{user_id}')
def put_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    user_data: UserPut
):
    statement = select(User).where(User.id == user_id)
    result = session.execute(statement)

    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    data = user_data.model_dump()

    for key, value in data.items():
        if key == 'password':
            setattr(user, 'hashed_password', hashed(value))
        else:
            setattr(user, key, value)

    session.commit()

    return user

@users_router.patch('/users/{user_id}', response_model=UserResponse)
def patch_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    user_data: UserPatch
):
    statement = select(User).where(User.id == user_id)
    result = session.execute(statement)

    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    data = user_data.model_dump(exclude_unset=True)

    for key, value in data.items():
        if key == 'password':
            setattr(user, 'hashed_password', hashed(value))
        else:
            setattr(user, key, value)

    session.commit()

    return user

@users_router.delete(
    '/users/{user_id}', 
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)]
)
def delete_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    current_user=Depends(get_current_user)
):
    if not (current_user.id == user_id or current_user.role == UserRoles.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you don't have rights to do this")
    
    statement = select(User).where(User.id == user_id)
    result = session.execute(statement)

    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')
    
    session.delete(user)
    session.commit()