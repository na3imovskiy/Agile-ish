import pytest
from sqlalchemy.orm import Session
from sqlalchemy import select

from schemas import ProjectStatus
from models import Project, UsersProjects
from users_test import register_second_user


def create_project(client_obj, title='first_title'):
    response = client_obj.post(
        '/projects',
        json={'title': title},
        headers={
            'X-CSRF-TOKEN': client_obj.cookies.get('csrf_access_token')
        }
    )
    return response

def add_user_to_project_request(client_obj, project_id, user_id):
    return client_obj.post(
        f'/projects/{project_id}/users',
        params={'user_id': user_id},
        headers={
            'X-CSRF-TOKEN': client_obj.cookies.get('csrf_access_token')
        }
    )


# GET PROJECTS

def test_get_all_projects(authenticated_admin_client):
    get_response = authenticated_admin_client.get('/projects/all')
    assert get_response.status_code == 200
    assert get_response.json() == []

    create_project(authenticated_admin_client)
    create_project(authenticated_admin_client)

    second_get_response = authenticated_admin_client.get('/projects/all')
    assert second_get_response.status_code == 200

    second_data = second_get_response.json()
    assert len(second_data) == 2


def test_get_all_projects_user(authenticated_client):
    response = authenticated_client.get('/projects/all')

    assert response.status_code == 403
    assert response.json() == {'detail': 'not enough rights'}


def test_get_projects(authenticated_admin_client, authenticated_client):
    response = authenticated_client.get('/projects/')
    assert response.status_code == 200
    assert response.json() == []

    create_project(authenticated_admin_client)
    create_project(authenticated_admin_client)

    response = authenticated_client.get('/projects/')
    assert response.status_code == 200
    assert response.json() == []


def test_get_project(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    create_data = create_response.json()

    response = authenticated_admin_client.get(
        f"/projects/{create_data['id']}"
    )

    assert response.status_code == 200
    assert response.json() == create_data


def test_get_nonexisting_project(authenticated_admin_client):
    response = authenticated_admin_client.get('/projects/-1')

    assert response.status_code == 404
    assert response.json() == {'detail': 'no such project'}


def test_get_project_user(authenticated_client, authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']
    user_id = authenticated_client.get('/auth/me').json()['id']

    add_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert add_response.status_code == 200

    response = authenticated_client.get(f'/projects/{project_id}')

    assert response.status_code == 200
    assert response.json()['id'] == project_id


def test_get_project_not_member(authenticated_client, authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_client.get(f'/projects/{project_id}')

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such project'

def test_get_all_projects_pagination(authenticated_admin_client):
    created_projects = []

    for i in range(25):
        response = create_project(
            authenticated_admin_client,
            title=f'Project {i + 1}'
        )
        assert response.status_code == 201
        created_projects.append(response.json())

    response = authenticated_admin_client.get(
        '/projects/all?limit=10&offset=0'
    )
    assert response.status_code == 200
    first_page = response.json()
    assert len(first_page) == 10

    response = authenticated_admin_client.get(
        '/projects/all?limit=10&offset=10'
    )
    assert response.status_code == 200
    second_page = response.json()
    assert len(second_page) == 10

    response = authenticated_admin_client.get(
        '/projects/all?limit=10&offset=20'
    )
    assert response.status_code == 200
    third_page = response.json()
    assert len(third_page) == 5

    all_projects = first_page + second_page + third_page
    all_ids = [project['id'] for project in all_projects]

    assert len(all_ids) == len(set(all_ids))

    expected_ids = [project['id'] for project in created_projects]
    assert all_ids == expected_ids

@pytest.mark.parametrize(
        'limit, offset',
        [
            (0, 0),
            (-1, 0),
            (101, 0),
            (10, -1),
            (-1, -1),
            (101, -1),
        ]
)
def test_get_all_projects_pagination_invalid(authenticated_admin_client, limit, offset):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    response = authenticated_admin_client.get(
        f'/projects/all?limit={limit}&offset={offset}'
    )
    assert response.status_code == 422

# POST PROJECT

def test_post_project_admin(authenticated_admin_client):
    response = create_project(authenticated_admin_client)
    assert response.status_code == 201

    get_response = authenticated_admin_client.get('/projects/')
    assert get_response.status_code == 200

    get_data = get_response.json()

    assert len(get_data) == 1
    assert get_data[0]['title'] == 'first_title'
    assert get_data[0]['status'] == ProjectStatus.TODO


def test_post_project_user(authenticated_client, test_engine):
    response = create_project(authenticated_client)
    assert response.status_code == 403

    with Session(test_engine) as session:
        projects = session.scalars(select(Project)).all()
        assert len(projects) == 0


# ADD USER TO PROJECT

def test_add_user_to_nonexistent_project(authenticated_admin_client):
    response = add_user_to_project_request(
        authenticated_admin_client,
        project_id=-1,
        user_id=1
    )

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such project'


def test_add_nonexistent_user_to_project(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        -1
    )

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such user'


def test_add_user_to_project(authenticated_admin_client, test_engine):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    registration_response = register_second_user(authenticated_admin_client)
    user_id = registration_response['id']

    response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )

    assert response.status_code == 200

    with Session(test_engine) as session:
        membership = session.get(UsersProjects, (user_id, project_id))
        assert membership is not None


def test_add_user_to_project_twice(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    registration_response = register_second_user(authenticated_admin_client)
    user_id = registration_response['id']

    first_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert first_response.status_code == 200

    second_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )

    assert second_response.status_code == 409
    assert second_response.json()['detail'] == 'this user is added already'


# DELETE PROJECT

def test_delete_project_admin(authenticated_admin_client, test_engine):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_admin_client.delete(
        f'/projects/{project_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 204

    with Session(test_engine) as session:
        project = session.get(Project, project_id)
        assert project is None


def test_delete_project_user(authenticated_client, authenticated_admin_client, test_engine):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_client.delete(
        f'/projects/{project_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 403

    with Session(test_engine) as session:
        project = session.get(Project, project_id)
        assert project is not None


def test_delete_nonexisting_project(authenticated_admin_client):
    response = authenticated_admin_client.delete(
        '/projects/-1',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such project'


# PATCH PROJECT

def test_patch_project_admin(authenticated_admin_client, test_engine):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_admin_client.patch(
        f'/projects/{project_id}',
        json={'status': ProjectStatus.CANCELED},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 200

    with Session(test_engine) as session:
        project = session.get(Project, project_id)
        assert project is not None
        assert project.status == ProjectStatus.CANCELED


def test_patch_project_user(authenticated_client, test_engine):
    create_response = create_project(authenticated_client)
    assert create_response.status_code == 403


def test_patch_nonexisting_project(authenticated_admin_client):
    response = authenticated_admin_client.patch(
        '/projects/-1',
        json={'status': ProjectStatus.CANCELED},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such project'


def test_empty_patch_project(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_admin_client.patch(
        f'/projects/{project_id}',
        json={},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 400
    assert response.json()['detail'] == 'empty request'


# GET PROJECT USERS

def test_get_project_users_admin(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    registration_response = register_second_user(authenticated_admin_client)
    user_id = registration_response['id']

    add_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert add_response.status_code == 200

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/users'
    )

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2

    returned_ids = {user['id'] for user in data}
    admin_id = authenticated_admin_client.get('/auth/me').json()['id']

    assert returned_ids == {admin_id, user_id}


def test_get_project_users_user(authenticated_client, authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']
    user_id = authenticated_client.get('/auth/me').json()['id']

    add_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert add_response.status_code == 200

    response = authenticated_client.get(
        f'/projects/{project_id}/users'
    )

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2


def test_get_project_users_not_member(authenticated_client, authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_client.get(
        f'/projects/{project_id}/users'
    )

    assert response.status_code == 403
    assert response.json()['detail'] == 'not enough rights'


def test_get_users_of_nonexisting_project(authenticated_admin_client):
    response = authenticated_admin_client.get('/projects/-1/users')

    assert response.status_code == 404
    assert response.json()['detail'] == 'no such project'


# DELETE USER FROM PROJECT

def test_delete_user_from_project(authenticated_admin_client, test_engine):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    registration_response = register_second_user(authenticated_admin_client)
    user_id = registration_response['id']

    add_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert add_response.status_code == 200

    response = authenticated_admin_client.delete(
        f'/projects/{project_id}/users/{user_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 204

    with Session(test_engine) as session:
        membership = session.get(UsersProjects, (user_id, project_id))
        assert membership is None


def test_delete_user_from_project_non_admin(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']
    user_id = authenticated_client.get('/auth/me').json()['id']

    add_response = add_user_to_project_request(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert add_response.status_code == 200

    response = authenticated_client.delete(
        f'/projects/{project_id}/users/{user_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 403

    with Session(test_engine) as session:
        membership = session.get(UsersProjects, (user_id, project_id))
        assert membership is not None


def test_delete_nonexisting_user_from_project(authenticated_admin_client):
    create_response = create_project(authenticated_admin_client)
    assert create_response.status_code == 201

    project_id = create_response.json()['id']

    response = authenticated_admin_client.delete(
        f'/projects/{project_id}/users/-1',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get(
                'csrf_access_token'
            )
        }
    )

    assert response.status_code == 404
    assert response.json()['detail'] == (
        "this user in not in this project or this project doens't exist"
    )
