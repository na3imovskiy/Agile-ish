from fastapi import FastAPI

from routers.users_router import users_router
from routers.tasks_router import tasks_router
from routers.projects_router import projects_router
from routers.auth_router import auth_router

app = FastAPI()

app.include_router(users_router)
app.include_router(tasks_router)
app.include_router(projects_router)
app.include_router(auth_router)