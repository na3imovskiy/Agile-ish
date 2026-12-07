import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Task, User
from users_test_data import default_user_data


def get_user_id(test_engine, email):
    with Session(test_engine) as session:
        statement = select(User).where(User.email == email)
        user = session.execute(statement).scalar_one()
        return user.id


def create_project(client):
    return client.post(
        '/projects/',
        json={'title': 'Test project'},
        headers={
            'X-CSRF-TOKEN': client.cookies.get('csrf_access_token')
        }
    )


def create_task(client, project_id, title='Test task', task_status='todo'):
    return client.post(
        '/tasks/',
        json={
            'title': title,
            'project_id': project_id,
            'status': task_status
        },
        headers={
            'X-CSRF-TOKEN': client.cookies.get('csrf_access_token')
        }
    )


def add_user_to_project(client, project_id, user_id):
    return client.post(
        f'/projects/{project_id}/users',
        params={'user_id': user_id},
        headers={
            'X-CSRF-TOKEN': client.cookies.get('csrf_access_token')
        }
    )


def check_task(data, task_id, project_id, title, task_status):
    assert data['id'] == task_id
    assert data['project_id'] == project_id
    assert data['title'] == title
    assert data['status'] == task_status


# GET TASKS

def test_get_tasks_admin(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    first_task = create_task(
        authenticated_admin_client,
        project_id,
        title='First task'
    )
    second_task = create_task(
        authenticated_admin_client,
        project_id,
        title='Second task'
    )

    assert first_task.status_code == 201
    assert second_task.status_code == 201

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/tasks/'
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2

    tasks_by_id = {task['id']: task for task in data}

    check_task(
        tasks_by_id[first_task.json()['id']],
        first_task.json()['id'],
        project_id,
        'First task',
        'todo'
    )

    check_task(
        tasks_by_id[second_task.json()['id']],
        second_task.json()['id'],
        project_id,
        'Second task',
        'todo'
    )


def test_get_tasks_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    response = authenticated_client.get(
        f'/projects/{project_id}/tasks/'
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_tasks_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    response = authenticated_client.get(
        f'/projects/{project_id}/tasks/'
    )

    assert response.status_code == 403


def test_get_tasks_nonexistent_project(authenticated_admin_client):
    response = authenticated_admin_client.get('/999999/tasks/')

    assert response.status_code == 404

def test_get_tasks_pagination(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    created_tasks = []

    for i in range(25):
        response = create_task(
            authenticated_admin_client,
            project_id,
            title=f'Task {i + 1}'
        )
        assert response.status_code == 201
        created_tasks.append(response.json())

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/tasks/?limit=10&offset=0'
    )
    assert response.status_code == 200
    first_page = response.json()
    assert len(first_page) == 10

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/tasks/?limit=10&offset=10'
    )
    assert response.status_code == 200
    second_page = response.json()
    assert len(second_page) == 10

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/tasks/?limit=10&offset=20'
    )
    assert response.status_code == 200
    third_page = response.json()
    assert len(third_page) == 5

    all_tasks = first_page + second_page + third_page
    all_ids = [task['id'] for task in all_tasks]

    assert len(all_ids) == len(set(all_ids))

    expected_ids = [task['id'] for task in created_tasks]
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
def test_get_tasks_pagination_invalid(authenticated_admin_client, limit, offset):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    response = authenticated_admin_client.get(
        f'/projects/{project_id}/tasks/?limit={limit}&offset={offset}'
    )
    assert response.status_code == 422

# GET TASK

def test_get_task_admin(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_admin_client.get(
        f'/tasks/{task_id}'
    )

    assert response.status_code == 200

    check_task(
        response.json(),
        task_id,
        project_id,
        'Test task',
        'todo'
    )


def test_get_task_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.get(
        f'/tasks/{task_id}'
    )

    assert response.status_code == 200


def test_get_task_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.get(
        f'/tasks/{task_id}'
    )

    assert response.status_code == 403


def test_get_nonexistent_task(authenticated_admin_client):
    response = authenticated_admin_client.get('/tasks/999999')

    assert response.status_code == 404


# POST TASK

def test_post_task_admin(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    response = create_task(
        authenticated_admin_client,
        project_id,
        title='New task',
        task_status='in_progress'
    )

    assert response.status_code == 201

    data = response.json()

    assert data['title'] == 'New task'
    assert data['project_id'] == project_id
    assert data['status'] == 'in_progress'
    assert 'id' in data


def test_post_task_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    response = create_task(
        authenticated_client,
        project_id
    )

    assert response.status_code == 201


def test_post_task_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    response = create_task(
        authenticated_client,
        project_id
    )

    assert response.status_code == 403


def test_post_task_nonexistent_project(authenticated_admin_client):
    response = create_task(
        authenticated_admin_client,
        999999
    )

    assert response.status_code == 404


# PUT TASK

def test_put_task_admin(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_admin_client.put(
        f'/tasks/{task_id}',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data['id'] == task_id
    assert data['project_id'] == project_id
    assert data['status'] == 'completed'
    assert data['title'] == 'Test task'


def test_put_task_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.put(
        f'/tasks/{task_id}',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 200
    assert response.json()['status'] == 'completed'


def test_put_task_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.put(
        f'/tasks/{task_id}',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 403


def test_put_nonexistent_task(authenticated_admin_client):
    response = authenticated_admin_client.put(
        '/tasks/999999',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 404


# PATCH TASK

def test_patch_task_admin(authenticated_admin_client):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id,
        title='Original task'
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_admin_client.patch(
        f'/tasks/{task_id}',
        json={'status': 'in_progress'},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data['id'] == task_id
    assert data['project_id'] == project_id
    assert data['title'] == 'Original task'
    assert data['status'] == 'in_progress'


def test_patch_task_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.patch(
        f'/tasks/{task_id}',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 200
    assert response.json()['status'] == 'completed'


def test_patch_task_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.patch(
        f'/tasks/{task_id}',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 403


def test_patch_nonexistent_task(authenticated_admin_client):
    response = authenticated_admin_client.patch(
        '/tasks/999999',
        json={'status': 'completed'},
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 404


# DELETE TASK

def test_delete_task_admin(authenticated_admin_client, test_engine):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_admin_client.delete(
        f'/tasks/{task_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 204

    with Session(test_engine) as session:
        task = session.get(Task, task_id)
        assert task is None


def test_delete_task_user(
    authenticated_client,
    authenticated_admin_client,
    test_engine
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    user_id = get_user_id(test_engine, default_user_data['email'])

    membership_response = add_user_to_project(
        authenticated_admin_client,
        project_id,
        user_id
    )
    assert membership_response.status_code == 200

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.delete(
        f'/tasks/{task_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 204

    with Session(test_engine) as session:
        task = session.get(Task, task_id)
        assert task is None


def test_delete_task_user_not_in_project(
    authenticated_client,
    authenticated_admin_client
):
    project_response = create_project(authenticated_admin_client)
    assert project_response.status_code == 201

    project_id = project_response.json()['id']

    task_response = create_task(
        authenticated_admin_client,
        project_id
    )
    assert task_response.status_code == 201

    task_id = task_response.json()['id']

    response = authenticated_client.delete(
        f'/tasks/{task_id}',
        headers={
            'X-CSRF-TOKEN': authenticated_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 403


def test_delete_nonexistent_task(authenticated_admin_client):
    response = authenticated_admin_client.delete(
        '/tasks/999999',
        headers={
            'X-CSRF-TOKEN': authenticated_admin_client.cookies.get('csrf_access_token')
        }
    )

    assert response.status_code == 404