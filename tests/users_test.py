import pytest
from sqlalchemy.orm import Session
from sqlalchemy import select
from faker import Faker

from models import User
from users_test_data import (
    default_user_data,
    admin_user_data,
    different_user_data,
    put_data,
    patch_data,
    patch_data_list,
    user_id_parameter,
    invalid_pagination_parameter
)
from schemas import UserRoles
from security import password_hash, hashed

fake = Faker('ru_RU')

def register_second_user(client_obj):
    response = client_obj.post(
        '/auth/register',
        json=different_user_data
    )
    assert response.status_code == 201
    return response.json()

def register_random_user(session):
    user = User(
        name=fake.name(),
        email=fake.email(),
        hashed_password=hashed('password123'),
        role=UserRoles.USER
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    return user


def get_user_id(test_engine, email):
    with Session(test_engine) as session:
        statement = select(User).where(User.email == email)
        user = session.execute(statement).scalar_one()
        return user.id


def check_default_user(data, user_id):
    assert data['id'] == user_id
    assert data['name'] == default_user_data['name']
    assert data['email'] == default_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data


def check_second_user(data, user_id):
    assert data['id'] == user_id
    assert data['name'] == different_user_data['name']
    assert data['email'] == different_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data


# GET USERS

def test_get_users(authenticated_admin_client):
    response = authenticated_admin_client.get('/users/')
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1

    second_user = register_second_user(authenticated_admin_client)

    response = authenticated_admin_client.get('/users/')
    assert response.status_code == 200
    data = response.json()

    users_by_email = {user['email']: user for user in data}

    admin_user = users_by_email[admin_user_data['email']]
    assert admin_user['name'] == admin_user_data['name']

    check_second_user(
        users_by_email[different_user_data['email']],
        second_user['id']
    )

    assert len(data) == 2

def test_get_users_pagination(authenticated_admin_client, test_engine):
    with Session(test_engine) as session:
        for _ in range(24):
            register_random_user(session)

    response = authenticated_admin_client.get('/users/?limit=10&offset=0')

    assert response.status_code == 200
    first_page = response.json()
    assert len(first_page) == 10

    response = authenticated_admin_client.get('/users/?limit=10&offset=10')

    assert response.status_code == 200
    second_page = response.json()
    assert len(second_page) == 10

    response = authenticated_admin_client.get('/users/?limit=10&offset=20')

    assert response.status_code == 200
    third_page = response.json()
    assert len(third_page) == 5

    all_ids = [
        user['id']
        for page in (first_page, second_page, third_page)
        for user in page
    ]

    assert len(all_ids) == len(set(all_ids))

    response = authenticated_admin_client.get('/users/')
    assert response.status_code == 200

@pytest.mark.parametrize(
        'limit, offset',
        invalid_pagination_parameter
    )
def test_get_users_invalid_pagination(authenticated_admin_client, limit, offset):
    response = authenticated_admin_client.get(f'/users/?limit={limit}&offset={offset}')
    assert response.status_code == 422

    
# GET USER

def test_get_user(authenticated_client, test_engine):
    user_id = get_user_id(test_engine, default_user_data['email'])

    response = authenticated_client.get(f'/users/{user_id}')
    assert response.status_code == 200
    check_default_user(response.json(), user_id)


def test_get_different_user(authenticated_client):
    second_user = register_second_user(authenticated_client)

    response = authenticated_client.get(f"/users/{second_user['id']}")
    assert response.status_code == 403


@pytest.mark.parametrize('user_id', user_id_parameter)
def test_get_nonexistent_user(authenticated_admin_client, user_id):
    response = authenticated_admin_client.get(f'/users/{user_id}')
    assert response.status_code == 404


# PUT USER

def test_put_user_admin(authenticated_admin_client, test_engine):
    second_user = register_second_user(authenticated_admin_client)
    user_id = second_user['id']

    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is not None

        old_hash = user.hashed_password

        response = authenticated_admin_client.put(
            f'/users/{user_id}',
            json=put_data,
            headers={
                'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == user_id
        assert data['name'] == put_data['name']
        assert data['email'] == put_data['email']
        assert data['role'] == UserRoles.USER
        assert user.hashed_password != old_hash
        assert password_hash.verify(put_data['password'], user.hashed_password)


def test_put_user(authenticated_client, test_engine):
    second_user = register_second_user(authenticated_client)
    second_user_id = second_user['id']
    current_user_id = get_user_id(test_engine, default_user_data['email'])

    with Session(test_engine) as session:
        second_user_db = session.get(User, second_user_id)
        assert second_user_db is not None

        response = authenticated_client.put(
            f'/users/{second_user_id}',
            json=put_data,
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 403

        current_user = session.get(User, current_user_id)
        assert current_user is not None
        old_hash = current_user.hashed_password

        response = authenticated_client.put(
            f'/users/{current_user_id}',
            json=put_data,
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(current_user)

        assert data['id'] == current_user_id
        assert data['name'] == put_data['name']
        assert data['email'] == put_data['email']
        assert data['role'] == UserRoles.USER
        assert current_user.hashed_password != old_hash
        assert password_hash.verify(put_data['password'], current_user.hashed_password)

@pytest.mark.parametrize('user_id_parameter', user_id_parameter)
def test_put_nonexisting_user(authenticated_admin_client, user_id_parameter):
    user_id = user_id_parameter

    response = authenticated_admin_client.put(
        f'/users/{user_id}',
        json=put_data,
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )
    assert response.status_code == 404


# PATCH USER

@pytest.mark.parametrize('patch_data_parameter', patch_data_list)
def test_patch_user_admin(authenticated_admin_client, test_engine, patch_data_parameter):
    second_user = register_second_user(authenticated_admin_client)
    user_id = second_user['id']

    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is not None

        old_hash = user.hashed_password

        response = authenticated_admin_client.patch(
            f'/users/{user_id}',
            json=patch_data_parameter,
            headers={
                'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == user_id

        if 'name' in patch_data_parameter:
            assert data['name'] == patch_data_parameter['name']

        if 'email' in patch_data_parameter:
            assert data['email'] == patch_data_parameter['email']

        if 'password' in patch_data_parameter:
            assert user.hashed_password != old_hash
            assert password_hash.verify(patch_data_parameter['password'], user.hashed_password)

        assert data['role'] == UserRoles.USER


@pytest.mark.parametrize('patch_data_parameter', patch_data_list)
def test_patch_user(authenticated_client, test_engine, patch_data_parameter):
    second_user = register_second_user(authenticated_client)
    second_user_id = second_user['id']
    current_user_id = get_user_id(test_engine, default_user_data['email'])

    with Session(test_engine) as session:
        user = session.get(User, current_user_id)
        assert user is not None
        old_hash = user.hashed_password

        response = authenticated_client.patch(
            f'/users/{second_user_id}',
            json=patch_data_parameter,
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 403

        response = authenticated_client.patch(
            f'/users/{current_user_id}',
            json=patch_data_parameter,
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == current_user_id

        if 'name' in patch_data_parameter:
            assert data['name'] == patch_data_parameter['name']

        if 'email' in patch_data_parameter:
            assert data['email'] == patch_data_parameter['email']

        if 'password' in patch_data_parameter:
            assert user.hashed_password != old_hash
            assert password_hash.verify(patch_data_parameter['password'], user.hashed_password)

        assert data['role'] == UserRoles.USER


@pytest.mark.parametrize('user_id', user_id_parameter)
def test_patch_nonexisting_user(authenticated_admin_client, user_id):
    response = authenticated_admin_client.patch(
        f'/users/{user_id}',
        json=patch_data,
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )
    assert response.status_code == 404


def test_patch_user_empty(authenticated_admin_client, test_engine):
    user_id = get_user_id(test_engine, admin_user_data['email'])

    response = authenticated_admin_client.patch(
        f'/users/{user_id}',
        json={},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )
    assert response.status_code == 400


# DELETE USER

def test_delete_user_admin(authenticated_admin_client, test_engine):
    second_user = register_second_user(authenticated_admin_client)
    user_id = second_user['id']

    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is not None

        response = authenticated_admin_client.delete(
            f'/users/{user_id}',
            headers={
                'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 204

    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is None


def test_delete_user(authenticated_client, test_engine):
    second_user = register_second_user(authenticated_client)
    second_user_id = second_user['id']
    current_user_id = get_user_id(test_engine, default_user_data['email'])

    with Session(test_engine) as session:
        user = session.get(User, second_user_id)
        assert user is not None

        response = authenticated_client.delete(
            f'/users/{second_user_id}',
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 403

        response = authenticated_client.delete(
            f'/users/{current_user_id}',
            headers={
                'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
            }
        )
        assert response.status_code == 204

    with Session(test_engine) as session:
        first_user = session.get(User, current_user_id)
        assert first_user is None

        second_user = session.get(User, second_user_id)
        assert second_user is not None


@pytest.mark.parametrize('user_id', user_id_parameter)
def test_delete_nonexisting_user(authenticated_admin_client, test_engine, user_id):
    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is None

    response = authenticated_admin_client.delete(
        f'/users/{user_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )
    assert response.status_code == 404