from authx import AuthX, AuthXConfig
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
def hashed(password):
    return password_hash.hash(password)

config = AuthXConfig()
config.JWT_SECRET_KEY = "SECRET KEY"
config. JWT_ACCESS_COOKIE_NAME = "my_access_token"
config.JWT_TOKEN_LOCATION = ["cookies"]

security = AuthX(config=config)