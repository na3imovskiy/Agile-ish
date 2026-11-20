from fastapi import APIRouter, Depends, status, HTTPException
from typing import Annotated
from sqlalchemy import select
from sqlalchemy.orm import Session


from database import get_session
from schemas import ProjectCreate, ProjectResponse
from models import Project

projects_router = APIRouter(
    tags=['Projects']
)

@projects_router.post('/projects/', status_code=status.HTTP_201_CREATED, response_model=ProjectResponse)
def post_project(
    session: Annotated[Session, Depends(get_session)],
    project_data: ProjectCreate
):
    project = Project(
        title = project_data.title
    )

    session.add(project)
    session.commit()

    return project

@projects_router.get('/projects/', response_model=list[ProjectResponse])
def get_projects(
    session: Annotated[Session, Depends(get_session)]
):
    statement = select(Project)
    result = session.execute(statement)

    projects = result.scalars().all()
    return projects

@projects_router.delete('/projects/{project_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    session: Annotated[Session, Depends(get_session)],
    project_id: int
):
    statement = select(Project).where(Project.id == project_id)
    result = session.execute(statement)

    project = result.scalar_one_or_none()

    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="no such project")

    session.delete(project)
    session.commit()