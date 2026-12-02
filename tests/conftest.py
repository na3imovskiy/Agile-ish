import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from database import Base, get_session
from main import app
from schemas import UserRoles
from users_test_data import default_user_data
import models

@pytest.fixture
def test_engine():
    engine = create_engine(
        'sqlite://',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()

@pytest.fixture
def client(test_engine):
    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()

@pytest.fixture
def registered_client(client):
    response = client.post(
        '/auth/register',
        json=default_user_data
    )
    assert response.status_code == 201
    return client

@pytest.fixture
def authenticated_client(registered_client):
    login_response = registered_client.post(
        '/auth/login',
        json={
            'email': default_user_data['email'],
            'password': default_user_data['password']
        }
    )

    assert login_response.status_code == 200

    login_data = login_response.json()
    assert 'access_token' in login_data

    return registered_client
    

@pytest.fixture
def authenticated_admin_client(authenticated_client, test_engine):
    with Session(test_engine) as session:
        statement = select(models.User).where(models.User.email == default_user_data['email'])
        user = session.execute(statement).scalar_one()
        user.role = UserRoles.ADMIN

        session.commit()

    return authenticated_client