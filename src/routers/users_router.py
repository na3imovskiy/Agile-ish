from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select

from models import User, UserRoles
from schemas import UserResponse, UserPatch, UserPut
from database import get_session
from security import hashed
from routers.auth_router import get_current_user, require_admin

users_router = APIRouter(
    tags=['Users']
)

@users_router.get(
    '/users/', 
    response_model=list[UserResponse],
    dependencies=[Depends(require_admin)]
)
def get_users(
    session: Annotated[Session, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)]=10,
    offset: Annotated[int, Query(ge=0)]=0
):
    statement = (
        select(User)
        .order_by(User.id)
        .limit(limit)
        .offset(offset)
    )

    users = session.scalars(statement).all()
    return users

@users_router.get('/users/{user_id}', response_model=UserResponse)
def get_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)]
):
    if user_id != current_user.id and current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you don't have rights to do it")
    
    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    return user

@users_router.put('/users/{user_id}', response_model=UserResponse)
def put_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    user_data: UserPut,
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias="X-CSRF-TOKEN")]
):
    if user_id != current_user.id and current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you don't have rights to do it")
    
    user = session.get(User, user_id)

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
    user_data: UserPatch,
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias="X-CSRF-TOKEN")]
):
    if user_id != current_user.id and current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you don't have rights to do it")

    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    data = user_data.model_dump(exclude_unset=True)


    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='no fields to update')
    
    for key, value in data.items():
        if key == 'password':
            setattr(user, 'hashed_password', hashed(value))
        else:
            setattr(user, key, value)

    session.commit()

    return user

@users_router.delete(
    '/users/{user_id}', 
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_user(
    session: Annotated[Session, Depends(get_session)],
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias="X-CSRF-TOKEN")]
):
    if user_id != current_user.id and current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="you don't have rights to do this")
    
    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')
    
    session.delete(user)
    session.commit()