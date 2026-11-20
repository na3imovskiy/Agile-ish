from fastapi import APIRouter, Depends, status, HTTPException
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_session
from models import Task
from schemas import TaskCreate, TaskResponse, TaskPut, TaskPatch

tasks_router = APIRouter(
    tags=['Tasks']
)

@tasks_router.get('/tasks/', response_model=list[TaskResponse])
def get_tasks(
    session: Annotated[Session, Depends(get_session)]
):
    statement = select(Task)
    result = session.execute(statement)

    tasks = result.scalars().all()
    return tasks


@tasks_router.get('/tasks/{task_id}', response_model=TaskResponse)
def get_task(
    session: Annotated[Session, Depends(get_session)],
    task_id: int
):
    statement = select(Task).where(Task.id == task_id)
    result = session.execute(statement)

    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')

    return task

@tasks_router.post('/tasks/', status_code=status.HTTP_201_CREATED, response_model=TaskResponse)
def post_task(
    session: Annotated[Session, Depends(get_session)],
    task_data: TaskCreate
):
    task = Task(
        title = task_data.title,
        project_id = task_data.project_id
    )

    session.add(task)
    session.commit()

    return task

@tasks_router.put('/tasks/{task_id}', response_model=TaskResponse)
def put_task(
    session: Annotated[Session, Depends(get_session)],
    task_id: int,
    task_data: TaskPut
):
    statement = select(Task).where(Task.id == task_id)
    result = session.execute(statement)

    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')

    data = task_data.model_dump()

    for key, value in data.items():
        setattr(task, key, value)

    session.commit()

    return task

@tasks_router.patch('/tasks/{task_id}', response_model=TaskResponse)
def patch_user(
    session: Annotated[Session, Depends(get_session)],
    task_id: int,
    task_data: TaskPatch
):
    statement = select(Task).where(Task.id == task_id)
    result = session.execute(statement)

    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')

    data = task_data.model_dump(exclude_unset=True)

    for key, value in data.items():
        setattr(task, key, value)

    session.commit()

    return task

@tasks_router.delete('/tasks/{task_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    session: Annotated[Session, Depends(get_session)],
    task_id: int
):
    statement = select(Task).where(Task.id == task_id)
    result = session.execute(statement)

    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='no such task')
    
    session.delete(task)
    session.commit()