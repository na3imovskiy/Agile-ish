import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import DeclarativeBase, Session

load_dotenv()

database_url = os.getenv('DATABASE_URL')
if database_url is None:
    raise RuntimeError("Database url is not set")

engine = create_engine(database_url)

class Base(DeclarativeBase):
    pass

def get_session():
    with Session(engine) as session:
        yield session