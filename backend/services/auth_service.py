import os
import jwt
from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

password_hash_manager = PasswordHash((Argon2Hasher(),))

SECRET_KEY = os.getenv("JWT_SECRET", "default_insecure_secret_for_development")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "30"))

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash_manager.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return password_hash_manager.hash(password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

