from pydantic import BaseModel

from models import TaskStatus, ProjectStatus, UserRoles

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRoles

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class UserPut(BaseModel):
    name: str
    email: str
    password: str

class UserPatch(BaseModel):
    name: str | None = None
    email: str | None = None
    password: str | None = None
    role: UserRoles | None = None

class UserLogin(BaseModel):
    email: str
    password: str



class Project(BaseModel):
    pass

class TaskCreate(BaseModel):
    title: str
    project_id: int
    status: TaskStatus

class TaskResponse(BaseModel):
    id: int
    title: str
    status: TaskStatus
    project_id: int

class TaskPut(BaseModel):
    title: str
    project_id: int
    status: TaskStatus

class TaskPatch(BaseModel):
    title: str | None = None
    project_id: int | None = None
    status: TaskStatus | None = None 

class ProjectCreate(BaseModel):
    title: str

class ProjectResponse(BaseModel):
    id: int
    title: str
    status: ProjectStatus
