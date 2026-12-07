from fastapi import APIRouter, Depends, status, HTTPException, Header, Query
from typing import Annotated
from sqlalchemy import select
from sqlalchemy.orm import Session


from database import get_session
from schemas import ProjectCreate, ProjectResponse, ProjectPatch, UserResponse
from models import Project, User, UsersProjects, UserRoles
from routers.auth_router import get_current_user, require_admin

projects_router = APIRouter(
    tags=['Projects']
)

@projects_router.get('/projects/all', response_model=list[ProjectResponse])
def get_all_projects(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)]=10,
    offset: Annotated[int, Query(ge=0)]=0
):
    if current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='not enough rights')

    statement = (
        select(Project)
        .order_by(Project.id)
        .limit(limit)
        .offset(offset)
    )
    projects = session.scalars(statement).all()

    return projects

@projects_router.get('/projects/', response_model=list[ProjectResponse])
def get_projects(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)]=10,
    offset: Annotated[int, Query(ge=0)]=0
):
    statement = (
        select(Project)
        .join(UsersProjects, UsersProjects.project_id == Project.id)
        .where(UsersProjects.user_id == current_user.id)
        .order_by(Project.id)
        .limit(limit)
        .offset(offset)
    )
    projects = session.scalars(statement).all()

    return projects

@projects_router.get('/projects/{project_id}', response_model=ProjectResponse)
def get_project(
    session: Annotated[Session, Depends(get_session)],
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)]
):
    if current_user.role != UserRoles.ADMIN:
        statement = (
            select(Project)
            .join(UsersProjects, UsersProjects.project_id == Project.id)
            .where(Project.id == project_id, UsersProjects.user_id == current_user.id)
        )

    else:
        statement = select(Project).where(Project.id == project_id)
        
    project = session.execute(statement).scalar_one_or_none()

    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such project')

    return project

@projects_router.post(
        '/projects/', 
        status_code=status.HTTP_201_CREATED, 
        response_model=ProjectResponse,
        dependencies=[Depends(require_admin)])
def post_project(
    session: Annotated[Session, Depends(get_session)],
    project_data: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias="X-CSRF-TOKEN")]
):
    project = Project(
        title = project_data.title
    )

    session.add(project)
    session.flush()

    creator = UsersProjects(
        user_id = current_user.id,
        project_id = project.id
    )

    session.add(creator)
    session.commit()
    session.refresh(project)

    return project
    
@projects_router.delete('/projects/{project_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    session: Annotated[Session, Depends(get_session)],
    project_id: int,
    current_user: Annotated[User, Depends(get_current_user)]
):
    if current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='not enough rights')
    
    project = session.get(Project, project_id)

    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="no such project")


    session.delete(project)
    session.commit()

@projects_router.patch('/projects/{project_id}')
def patch_project(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    project_id: int,
    project_data: ProjectPatch
):
    if current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='not enough rights')

    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such project')

    data = project_data.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='empty request')

    for key, value in data.items():
        setattr(project, key, value)

    session.commit()
    session.refresh(project)

    return project

@projects_router.get('/projects/{project_id}/users', response_model=list[UserResponse])
def get_project_users(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int,
    limit: Annotated[int, Query(ge=1, le=100)]=10,
    offset: Annotated[int, Query(ge=0)]=0
):
    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='no such project'
        )

    if current_user.role != UserRoles.ADMIN:
        membership = session.get(UsersProjects, (current_user.id, project_id))
        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='not enough rights'
            )

    statement = (
        select(User)
        .join(UsersProjects, UsersProjects.user_id == User.id)
        .where(UsersProjects.project_id == project_id)
        .order_by(User.id)
        .limit(limit)
        .offset(offset)
    )

    return session.scalars(statement).all()

@projects_router.post('/projects/{project_id}/users')
def add_user_to_project(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int,
    user_id: int,
    csrf_token: Annotated[str, Header(alias="X-CSRF-TOKEN")]
):
    if current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='not enough rights')

    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such project')

    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such user')

    statement = (
        select(UsersProjects)
        .where(
            UsersProjects.user_id == user_id,
            UsersProjects.project_id == project_id
        )
    )
    
    user_in_project = session.execute(statement).scalar_one_or_none()
    if user_in_project is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='this user is added already')

    new_user_in_project = UsersProjects(
        user_id = user.id,
        project_id = project_id
    )

    session.add(new_user_in_project)
    session.commit()
    session.refresh(new_user_in_project)

    return new_user_in_project

@projects_router.delete('/projects/{project_id}/users/{user_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user_from_project(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    project_id: int,
    user_id: int
):  
    if current_user.role != UserRoles.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=' not enough rights')
    
    user_in_project = session.get(UsersProjects, (user_id, project_id))

    if user_in_project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="this user in not in this project or this project doens't exist")

    session.delete(user_in_project)
    session.commit()

