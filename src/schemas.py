from pydantic import BaseModel, EmailStr

from models import TaskStatus, ProjectStatus, UserRoles

class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: UserRoles

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserPut(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserPatch(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    password: str | None = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str



class TaskCreate(BaseModel):
    title: str
    project_id: int
    status: TaskStatus

class TaskResponse(BaseModel):
    id: int
    title: str
    status: TaskStatus
    project_id: int

class TaskUserPut(BaseModel):
    status: TaskStatus

class TaskUserPatch(BaseModel):
    status: TaskStatus | None = None 



class ProjectCreate(BaseModel):
    title: str

class ProjectResponse(BaseModel):
    id: int
    title: str
    status: ProjectStatus

class ProjectPatch(BaseModel):
    title: str | None = None
    status: ProjectStatus | None = None