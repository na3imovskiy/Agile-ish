from pydantic import BaseModel, EmailStr, Field, StringConstraints, model_validator
from typing import Annotated

from models import TaskStatus, ProjectStatus, UserRoles

user_name_scheme = Annotated[
        str, 
        StringConstraints(
            min_length=2, 
            max_length=40,
            strip_whitespace=True
        )
    ]

password_scheme = Annotated[
    str,
    Field(
        min_length=8,
        max_length=128
    )
]

login_password_scheme = Annotated[
    str,
    Field(max_length=128)
]

task_title_scheme = Annotated[
    str,
    StringConstraints(
        min_length=2,
        max_length=120,
        strip_whitespace=True
    )
]

project_title_scheme = Annotated[
    str,
    StringConstraints(
        min_length=2,
        max_length=60,
        strip_whitespace=True
    )
]

project_id_scheme = Annotated[
    int, 
    Field(
        gt=0
    )
]


class UserResponse(BaseModel):
    id: int
    name: user_name_scheme 
    email: EmailStr
    role: UserRoles

class UserCreate(BaseModel):
    name: user_name_scheme
    email: EmailStr
    password: password_scheme

class UserPut(BaseModel):
    name: user_name_scheme
    email: EmailStr
    password: password_scheme

class UserPatch(BaseModel):
    name: user_name_scheme | None = None
    email: EmailStr | None = None
    password: password_scheme | None = None

    @model_validator(mode='after')
    def reject_null_values(self):
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
            
        return self

class UserLogin(BaseModel):
    email: EmailStr
    password: login_password_scheme


class TaskCreate(BaseModel):
    title: task_title_scheme
    project_id: project_id_scheme
    status: TaskStatus

class TaskResponse(BaseModel):
    id: int
    title: task_title_scheme
    status: TaskStatus
    project_id: project_id_scheme

class TaskUserPut(BaseModel):
    status: TaskStatus

class TaskUserPatch(BaseModel):
    status: TaskStatus | None = None 

    @model_validator(mode='after')
    def reject_null_values(self):
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
            
        return self


class ProjectCreate(BaseModel):
    title: project_title_scheme

class ProjectResponse(BaseModel):
    id: project_id_scheme
    title: project_title_scheme
    status: ProjectStatus

class ProjectPatch(BaseModel):
    title: project_title_scheme | None = None
    status: ProjectStatus | None = None

    @model_validator(mode='after')
    def reject_null_values(self):
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
            
        return self