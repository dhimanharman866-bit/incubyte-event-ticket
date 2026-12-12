import os

import bcrypt
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import create_engine, text

app = FastAPI()
engine = create_engine(os.environ["DATABASE_URL"])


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


@app.post("/api/auth/register", status_code=201)
def register(data: Credentials):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    with engine.begin() as db:
        user = (
            db.execute(
                text("""
            INSERT INTO users(email,password_hash) VALUES (:email,:hashed)
            ON CONFLICT(email) DO NOTHING RETURNING id,email,is_admin
        """),
                dict(email=data.email.lower(), hashed=hashed),
            )
            .mappings()
            .first()
        )
        if not user:
            raise HTTPException(409, "Email already registered")
        return user


from datetime import datetime, timedelta, timezone

import jwt


@app.post("/api/auth/login")
def login(data: Credentials):
    with engine.connect() as db:
        user = (
            db.execute(
                text("SELECT * FROM users WHERE email=:email"),
                dict(email=data.email.lower()),
            )
            .mappings()
            .first()
        )
    if not user or not bcrypt.checkpw(
        data.password.encode(), user.password_hash.encode()
    ):
        raise HTTPException(401, "Invalid email or password")
    token = issue_token(user.id)
    return dict(access_token=token, token_type="bearer", is_admin=user.is_admin)


def issue_token(user_id):
    return jwt.encode(
        {"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(hours=4)},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )
