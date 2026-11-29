import pytest
from sqlalchemy.orm import Session

from models import User

default_user_data = {
    'name': 'Test User',
    'email': 'test_email@example.com',
    'password': 'test-password'
}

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


def test_register_user(client, test_engine):
    response = client.post(
        '/auth/register',
        json=default_user_data
    )
    assert response.status_code == 201

    data = response.json()

    assert data['name'] == default_user_data['name']
    assert data['email'] == default_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data

    with Session(test_engine) as session:
        user = session.get(User, data['id'])

        assert user is not None
        assert user.name == default_user_data['name']
        assert user.email == default_user_data['email']


def test_register_duplicate_email(client):
    first_response = client.post('/auth/register', json=default_user_data)
    second_response = client.post('/auth/register', json=default_user_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409

@pytest.mark.parametrize('email', [
    'invalid_email',
    'test@',
    '@example.com'
])
def test_register_invalid_email(client, email):
    response = client.post(
        '/auth/register',
        json={
            'name': default_user_data['name'],
            'email': email,
            'password': default_user_data['password']
        }
    )

    assert response.status_code == 422

def test_login(registered_client):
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

@pytest.mark.parametrize(
    'email, password', 
    [
        ('test_email@example.com', 'wrong-password'),
        ('wrong_email@example.com', 'test-password')
    ]
)

def test_invalid_login(registered_client, email, password):
    login_response = registered_client.post(
        '/auth/login',
        json={
            'email': email,
            'password': password
        }
    )

    assert login_response.status_code == 401

def test_profile(authenticated_client):
    response = authenticated_client.get('/auth/me')

    assert response.status_code == 200

    data = response.json()
    assert data['name'] == default_user_data['name']
    assert data['email'] == default_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data