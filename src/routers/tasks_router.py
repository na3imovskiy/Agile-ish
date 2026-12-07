from fastapi import APIRouter, Depends, status, HTTPException, Header, Query
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_session
from models import Task, User, Project, UserRoles, UsersProjects
from schemas import TaskCreate, TaskResponse, TaskUserPut, TaskUserPatch
from routers.auth_router import get_current_user

tasks_router = APIRouter(
    tags=['Tasks']
)

def check_project(
    session, project_id, current_user
):
    project = session.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No such project",
        )

    if current_user.role == UserRoles.ADMIN:
        return project

    user_project = session.get(UsersProjects, (current_user.id, project_id))

    if user_project is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not in this project",
        )  

    return project


@tasks_router.get('/projects/{project_id}/tasks/', response_model=list[TaskResponse])
def get_tasks(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    project_id: int,
    limit: Annotated[int, Query(ge=1, le=100)]=10,
    offset: Annotated[int, Query(ge=0)]=0
):
    check_project(session, project_id, current_user)

    statement = (
        select(Task)
        .where(Task.project_id == project_id)
        .order_by(Task.id)
        .limit(limit)
        .offset(offset)
    )
    tasks = session.scalars(statement).all()

    return tasks


@tasks_router.get('/tasks/{task_id}', response_model=TaskResponse)
def get_task(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int
):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')

    check_project(session, task.project_id, current_user)

    return task

@tasks_router.post('/tasks/', status_code=status.HTTP_201_CREATED, response_model=TaskResponse)
def post_task(
    session: Annotated[Session, Depends(get_session)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    current_user: Annotated[User, Depends(get_current_user)],
    task_data: TaskCreate
):
    check_project(session, task_data.project_id, current_user)
    
    task = Task(**task_data.model_dump())

    session.add(task)
    session.commit()
    session.refresh(task)

    return task

@tasks_router.put('/tasks/{task_id}', response_model=TaskResponse)
def put_task(
    session: Annotated[Session, Depends(get_session)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int,
    task_data: TaskUserPut
):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')
    
    check_project(session, task.project_id, current_user)

    data = task_data.model_dump()
    for key, value in data.items():
        setattr(task, key, value)

    session.commit()
    session.refresh(task)

    return task

@tasks_router.patch('/tasks/{task_id}', response_model=TaskResponse)
def patch_task(
    session: Annotated[Session, Depends(get_session)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int,
    task_data: TaskUserPatch
):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')
    
    check_project(session, task.project_id, current_user)

    data = task_data.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(task, key, value)

    session.commit()
    session.refresh(task)

    return task

@tasks_router.delete('/tasks/{task_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    session: Annotated[Session, Depends(get_session)],
    csrf_token: Annotated[str, Header(alias='X-CSRF-TOKEN')],
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int
):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')

    check_project(session, task.project_id, current_user)

    session.delete(task)
    session.commit()