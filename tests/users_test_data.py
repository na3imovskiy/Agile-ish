default_user_data = {
    'name': 'Test User',
    'email': 'test_email@example.com',
    'password': 'test-password'
}

different_user_data = {
    'name': 'Second User',
    'email': 'second_email@example.com',
    'password': 'second-password'    
}

admin_user_data = {
    'name': 'Admin User',
    'email': 'admin_email@example.com',
    'password': 'admin-password'    
}

put_data = {
    'name': 'new_name', 
    'email': 'new_email@example.com', 
    'password': 'new_password'
}

patch_data_list = [
    {'name': 'new_name', 'email': 'new_email@example.com', 'password': 'new_password'},
    {'email': 'new_email@example.com', 'password': 'new_password'},
    {'name': 'new_name', 'password': 'new_password'},
    {'name': 'new_name', 'email': 'new_email@example.com'},
    {'email': 'new_email@example.com', 'password': 'new_password'},
    {'name': 'new_name'},
    {'email': 'new_email@example.com'},
    {'password': 'new_password'}
]

patch_data = {'email': 'new_email@example.com', 'password': 'new_password'}

user_id_parameter = [
    0,
    -1,
    2,
    999
]