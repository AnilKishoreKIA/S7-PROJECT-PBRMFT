import hashlib
import hmac
import os
import re

from fastapi import APIRouter, Header, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field

from models.user import create_user, find_user_by_email, find_user_by_id, serialize_user

router = APIRouter()

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class RegisterRequest(BaseModel):
    username: str | None = None
    fullName: str | None = None
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def _hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 260000).hex()
    return f"pbkdf2_sha256$260000${salt}${digest}"


def _check_pbkdf2(stored_hash: str, password: str) -> bool:
    try:
        algorithm, iterations, salt, digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
        return hmac.compare_digest(candidate, digest)
    except (TypeError, ValueError):
        return False


def _check_werkzeug_scrypt(stored_hash: str, password: str) -> bool:
    try:
        method, salt, digest = stored_hash.split("$", 2)
        name, n, r, p = method.split(":")
        if name != "scrypt":
            return False
        candidate = hashlib.scrypt(
            password.encode(),
            salt=salt.encode(),
            n=int(n),
            r=int(r),
            p=int(p),
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except (TypeError, ValueError):
        return False


def _check_password(stored_hash: str, password: str) -> bool:
    return _check_pbkdf2(stored_hash, password) or _check_werkzeug_scrypt(stored_hash, password)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> dict:
    username = (payload.username or payload.fullName or "").strip()
    email = payload.email.strip().lower()

    if not username:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if not EMAIL_PATTERN.match(email):
        raise HTTPException(status_code=400, detail="A valid email is required.")
    if find_user_by_email(email):
        raise HTTPException(status_code=409, detail="Email already registered.")

    user = create_user(username, email, _hash_password(payload.password))
    return {"success": True, "message": "Account created successfully.", "user": serialize_user(user)}


@router.post("/login")
def login(payload: LoginRequest) -> dict:
    user = find_user_by_email(payload.email.strip().lower())

    if not user or not _check_password(user["password_hash"], payload.password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return {"success": True, "message": "Login successful.", "user": serialize_user(user)}


@router.get("/profile")
def profile(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    user_id: str | None = Query(default=None),
) -> dict:
    resolved_user_id = x_user_id or user_id

    if not resolved_user_id:
        raise HTTPException(status_code=401, detail="Missing user session.")

    user = find_user_by_id(resolved_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    return {"success": True, "user": serialize_user(user)}
