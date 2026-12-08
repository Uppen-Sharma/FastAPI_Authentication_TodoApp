from datetime import datetime
from sqlmodel import Field, SQLModel, create_engine

from app.config import MYSQL_URL

# MySQL connection and check if alive befre using it
engine = create_engine(MYSQL_URL, pool_pre_ping=True)


# users table
class UserRow(SQLModel, table=True):
    __tablename__ = "users"
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(max_length=30, unique=True)
    password_hash: str = Field(max_length=255)
    role: str = "client"


# todos table
class TodoRow(SQLModel, table=True):
    __tablename__ = "todos"
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    title: str = Field(max_length=100)
    done: bool = False


# refresh_tokens table
class SessionRow(SQLModel, table=True):
    __tablename__ = "refresh_tokens"
    id: str = Field(primary_key=True, max_length=32)
    family_id: str = Field(max_length=32, index=True)
    user_id: int = Field(foreign_key="users.id")
    expiry: datetime
    replaced_at: datetime | None = None
    replaced_by: str | None = Field(default=None, max_length=32)