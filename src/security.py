import os
from authx import AuthX, AuthXConfig
from pwdlib import PasswordHash
from fastapi import Header
from dotenv import load_dotenv

password_hash = PasswordHash.recommended()
def hashed(password: str) -> str :
    return password_hash.hash(password)

load_dotenv()
config = AuthXConfig()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
config.JWT_SECRET_KEY = JWT_SECRET_KEY

if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not set")

config.JWT_ACCESS_COOKIE_NAME = "my_access_token"
config.JWT_TOKEN_LOCATION = ["cookies"]
config.JWT_COOKIE_CSRF_PROTECT=True
config.JWT_COOKIE_SECURE=False

security = AuthX(config=config)


