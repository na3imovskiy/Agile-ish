from authx import AuthX, AuthXConfig
from pwdlib import PasswordHash
from fastapi import Header

password_hash = PasswordHash.recommended()
def hashed(password):
    return password_hash.hash(password)

config = AuthXConfig()
config.JWT_SECRET_KEY = "ed06472801c3eb40d664a2282c5f0de280ffc95c0485cac733c38430924970ad"
config.JWT_ACCESS_COOKIE_NAME = "my_access_token"
config.JWT_TOKEN_LOCATION = ["cookies"]
config.JWT_COOKIE_CSRF_PROTECT=True
config.JWT_COOKIE_SECURE=False

security = AuthX(config=config)

def require_csrf(
    csrf_token: str = Header(alias="X-CSRF-TOKEN")
):
    return csrf_token