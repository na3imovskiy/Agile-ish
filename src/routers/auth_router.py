import os
from fastapi import APIRouter, Depends, status, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Annotated


from database import get_session
from schemas import UserResponse, UserCreate, UserLogin
from models import User, UserRoles
from security import security, config, hashed, password_hash

auth_router = APIRouter(prefix='/auth', tags=['Auth'])


def get_user_by_email(user_data, session):
    statement = select(User).where(User.email == user_data.email)
    result = session.execute(statement)
    user = result.scalar_one_or_none()

    return user

def get_user_by_id(user_id, session):
    statement = select(User).where(User.id == int(user_id))
    result = session.execute(statement)
    user = result.scalar_one_or_none()

    return user

def get_current_user(
    session: Annotated[Session, Depends(get_session)],
    credentials = Depends(security.access_token_required)
    ):
    user_id = int(credentials.sub)
    user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='unathorized')
    
    return user

def require_admin(
    user: Annotated[User, Depends(get_current_user)]
    ):
    if user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='user have to be an admin')

    return user

@auth_router.post('/register', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    session: Annotated[Session, Depends(get_session)],
    user_data: UserCreate
):
    user = get_user_by_email(user_data, session)
    
    if user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='email is already registered')

    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hashed(user_data.password)
    )

    session.add(user)
    session.commit()

    return user

@auth_router.post("/login")
def login(
    user_data: UserLogin,
    session: Annotated[Session, Depends(get_session)],
    response: Response
    ):
    user = get_user_by_email(user_data, session)

    if (
        user is None or
        not password_hash.verify(user_data.password, user.hashed_password)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Incorrect email or password')


    token = security.create_access_token(uid=str(user.id))
    security.set_access_cookies(token, response)
    return {"access_token": token}

@auth_router.get("/me", response_model=UserResponse)
def get_me(
    user = Depends(get_current_user)
):
    return user

@auth_router.post('/register/admin', response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_admin(
    session: Annotated[Session, Depends(get_session)],
    user_data: UserCreate,
    admin_secret: str
):
    env_secret = os.getenv('ADMIN_REGISTRATION_SECRET')
    if admin_secret != env_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='wrong secret')
    
    user = get_user_by_email(user_data, session)
    
    if user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='email is already registered')

    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hashed(user_data.password),
        role=UserRoles.ADMIN
    )

    session.add(user)
    session.commit()

    return user

# @auth_router.get("/protected", dependencies=[Depends(security.access_token_required)])
# def protected():
#     return {"data": "TOP_SECRET"}