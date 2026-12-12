import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)
from sqlalchemy import text

from backend.database import engine

router = APIRouter()


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def valid_length(cls, value):
        if len(value.encode()) > 72:
            raise ValueError("Password exceeds 72 bytes")
        return value


@router.post("/api/auth/register", status_code=201)
def register(data: Credentials):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    with engine.begin() as db:
        user = (
            db.execute(
                text("""
            INSERT INTO users(email,password_hash) VALUES (:email,:hashed)
            ON CONFLICT(email) DO NOTHING RETURNING id,email,is_admin
        """),
                {"email": data.email.lower(), "hashed": hashed},
            )
            .mappings()
            .first()
        )
        if not user:
            raise HTTPException(409, "Email already registered")
        return user


@router.post("/api/auth/login")
def login(data: Credentials):
    with engine.connect() as db:
        user = (
            db.execute(
                text("SELECT * FROM users WHERE email=:email"),
                {"email": data.email.lower()},
            )
            .mappings()
            .first()
        )
    if not user or not bcrypt.checkpw(
        data.password.encode(), user.password_hash.encode()
    ):
        raise HTTPException(401, "Invalid email or password")
    token = issue_token(user.id)
    return {"access_token": token, "token_type": "bearer", "is_admin": user.is_admin}


def issue_token(user_id):
    return jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(hours=4)},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


def decode_user_id(token):
    try:
        claims = jwt.decode(
            token.credentials if token else "",
            os.environ["JWT_SECRET"],
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "Please sign in") from None


def current_user(token=Depends(HTTPBearer(auto_error=False))):
    uid = decode_user_id(token)
    with engine.connect() as db:
        user = (
            db.execute(
                text("SELECT id,email,is_admin FROM users WHERE id=:id"), {"id": uid}
            )
            .mappings()
            .first()
        )
    if not user:
        raise HTTPException(401, "Please sign in")
    return user


def require_admin(user=Depends(current_user)):
    if not user.is_admin:
        raise HTTPException(403, "Administrator required")
    return user
