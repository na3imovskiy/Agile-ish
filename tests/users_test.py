import pytest
from sqlalchemy.orm import Session

from models import User
from users_test_data import default_user_data, different_user_data, put_data, patch_data, patch_data_list, user_id_parameter
from schemas import UserRoles
from security import password_hash

def register_second_user(client_obj):
    registration_response = client_obj.post(
        '/auth/register',
        json=different_user_data
    )
    assert registration_response.status_code == 201
    return registration_response

def check_default_user(data):
    assert data['id'] == 1
    assert data['name'] == default_user_data['name']
    assert data['email'] == default_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data

def check_second_user(data):
    assert data['id'] == 2
    assert data['name'] == different_user_data['name']
    assert data['email'] == different_user_data['email']
    assert 'password' not in data
    assert 'hashed_password' not in data

    #tests
    #get_users
def test_get_users(authenticated_admin_client):
    response = authenticated_admin_client.get('/users/')
    assert response.status_code == 200
    data = response.json()
    

    assert data[0]['name'] == default_user_data['name']

    register_second_user(authenticated_admin_client)

    response = authenticated_admin_client.get('/users/')
    assert response.status_code == 200
    data = response.json()

    users_by_id = {user['id']: user for user in data}
    check_default_user(users_by_id[1])
    check_second_user(users_by_id[2])

    assert len(data) == 2

    #get_user
def test_get_user(authenticated_client):
    response = authenticated_client.get('/users/1')
    assert response.status_code == 200
    data = response.json()
    check_default_user(data)

def test_get_different_user(authenticated_client):
    register_second_user(authenticated_client)
    response = authenticated_client.get('/users/2')
    assert response.status_code == 403

@pytest.mark.parametrize('user_id', user_id_parameter)
def test_get_nonexistent_user(authenticated_admin_client, user_id):
    response = authenticated_admin_client.get(f'/users/{user_id}')
    assert response.status_code == 404

    #put_user
def test_put_user_admin(authenticated_admin_client, test_engine):
    register_second_user(authenticated_admin_client)
    with Session(test_engine) as session:
        user = session.get(User, 2)
        assert user is not None

        old_hash = user.hashed_password

        response = authenticated_admin_client.put(
            '/users/2', 
            json=put_data, headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == 2
        assert data['name'] == put_data['name']
        assert data['email'] == put_data['email']
        assert data['role'] == UserRoles.USER
        assert user.hashed_password != old_hash
        assert password_hash.verify(put_data['password'], user.hashed_password)

def test_put_user(authenticated_client, test_engine):
    register_second_user(authenticated_client)
    with Session(test_engine) as session:
        second_user = session.get(User, 2)
        assert second_user is not None
        response = authenticated_client.put(
            '/users/2', 
            json=put_data, headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 403

        current_user = session.get(User, 1)
        assert current_user is not None
        old_hash = current_user.hashed_password

        response = authenticated_client.put(
            '/users/1', 
            json=put_data, headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(current_user)

        assert data['id'] == 1
        assert data['name'] == put_data['name']
        assert data['email'] == put_data['email']
        assert data['role'] == UserRoles.USER
        assert current_user.hashed_password != old_hash
        assert password_hash.verify(put_data['password'], current_user.hashed_password)

def test_put_nonexisting_user(authenticated_admin_client):
    response = authenticated_admin_client.put(
        '/users/2', 
        json=put_data, headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
    )
    assert response.status_code == 404

@pytest.mark.parametrize('patch_data_parameter', patch_data_list)
def test_patch_user_admin(authenticated_admin_client, test_engine, patch_data_parameter):
    register_second_user(authenticated_admin_client)
    with Session(test_engine) as session:
        user = session.get(User, 2)
        assert user is not None

        old_hash = user.hashed_password

        response = authenticated_admin_client.patch(
            '/users/2', 
            json=patch_data_parameter, headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == 2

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
    register_second_user(authenticated_client)
    with Session(test_engine) as session:
        user = session.get(User, 1)
        assert user is not None
        old_hash = user.hashed_password

        response = authenticated_client.patch(
            '/users/2', 
            json=patch_data_parameter, headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 403

        response = authenticated_client.patch(
            '/users/1', 
            json=patch_data_parameter, headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 200
        data = response.json()

        session.refresh(user)

        assert data['id'] == 1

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
        json=patch_data, headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
    )
    assert response.status_code == 404

def test_patch_user_empty(authenticated_admin_client):
    response = authenticated_admin_client.patch(
        f'/users/1', 
        json={}, headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
    )
    assert response.status_code == 400

def test_delete_user_admin(authenticated_admin_client, test_engine):
    register_second_user(authenticated_admin_client)

    with Session(test_engine) as session:
        user = session.get(User, 2)
        assert user is not None

        response = authenticated_admin_client.delete(
            '/users/2',
            headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 204

    with Session(test_engine) as session:
        user = session.get(User, 2)
        assert user is None

def test_delete_user(authenticated_client, test_engine):
    register_second_user(authenticated_client)

    with Session(test_engine) as session:
        user = session.get(User, 2)
        assert user is not None

        response = authenticated_client.delete(
            '/users/2',
            headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 403

        response = authenticated_client.delete(
            '/users/1',
            headers={'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')}
        )
        assert response.status_code == 204

    with Session(test_engine) as session:
        first_user = session.get(User, 1)
        assert first_user is None

        second_user = session.get(User, 2)
        assert second_user is not None

@pytest.mark.parametrize('user_id', user_id_parameter)
def test_delete_nonexisting_user(authenticated_admin_client, test_engine, user_id):
    with Session(test_engine) as session:
        user = session.get(User, user_id)
        assert user is None

    response = authenticated_admin_client.delete(
        f'/users/{user_id}',
        headers={'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')}
    )
    assert response.status_code == 404

    
