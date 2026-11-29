import pytest
from sqlalchemy.orm import Session

from models import User

def test_register_user(client, test_engine):
    response = client.post(
        '/auth/register',
        json={
            'name': 'Test User',
            'email': 'test_email@example.com',
            'password': 'test-password'
        }
    )
    assert response.status_code == 201

    data = response.json()

    assert data['name'] == 'Test User'
    assert data['email'] == 'test_email@example.com'
    assert 'password' not in data
    assert 'hashed_password' not in data

    with Session(test_engine) as session:
        user = session.get(User, data['id'])

        assert user is not None
        assert user.name == 'Test User'
        assert user.email =='test_email@example.com'


def test_register_duplicate_email(client):
    user_data = {
        'name': 'Test User',
        'email': 'test_email@example.com',
        'password': 'test-password'
    }

    first_response = client.post('/auth/register', json=user_data)
    second_response = client.post('/auth/register', json=user_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409

# @pytest.mark.parametrize('email', [
#     'invalid_email',
#     'test@',
#     '@example.com'
# ])
# def test_register_invalid_email(client, email):
#     response = client.post(
#         '/auth/register',
#         json={
#             'name': 'Test User',
#             'email': email,
#             'password': 'test-password'
#         }
#     )

#     assert response.status_code == 422

def test_login(client):
    user_data = {
        'name': 'Test User',
        'email': 'test_email@example.com',
        'password': 'test-password'
    }

    register_response = client.post(
        '/auth/register',
        json=user_data
    )

    assert register_response.status_code == 201

    register_data = register_response.json()

    login_response = client.post(
        '/auth/login',
        json={
            'email': user_data['email'],
            'password': user_data['password']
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
def test_invalid_login(client, email, password):
    user_data = {
        'name': 'Test User',
        'email': 'test_email@example.com',
        'password': 'test-password'
    }

    register_response = client.post(
        '/auth/register',
        json=user_data
    )

    assert register_response.status_code == 201

    register_data = register_response.json()

    login_response = client.post(
        '/auth/login',
        json={
            'email': email,
            'password': password
        }
    )

    assert login_response.status_code == 401
    