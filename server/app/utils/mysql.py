from datetime import datetime, timezone
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel, create_engine

from app.config import MYSQL_URL

# MySQL connection and check if alive befre using it
engine = create_engine(MYSQL_URL, pool_pre_ping=True)


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


# users table
class UserRow(SQLModel, table=True):
    __tablename__ = "users"
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(max_length=30, unique=True)
    password_hash: str = Field(max_length=255)
    role: str = "client"
    created_at: datetime = Field(default_factory=utc_now)
    #creates a bydirectional relationship between UserRow and TodoRow, CategoryRow, and SessionRow
    todos: list["TodoRow"] = Relationship(back_populates="user")
    categories: list["CategoryRow"] = Relationship(back_populates="user")
    sessions: list["SessionRow"] = Relationship(back_populates="user")


# categories table
class CategoryRow(SQLModel, table=True):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("name", name="uq_category_name"),)

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=50)
    user_id: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=utc_now)

    user: UserRow = Relationship(back_populates="categories")
    todos: list["TodoRow"] = Relationship(back_populates="category")


# todos table
class TodoRow(SQLModel, table=True):
    __tablename__ = "todos"
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    category_id: int | None = Field(default=None, foreign_key="categories.id")
    title: str = Field(max_length=100)
    done: bool = False
    created_at: datetime = Field(default_factory=utc_now)

    user: UserRow = Relationship(back_populates="todos")
    category: CategoryRow | None = Relationship(back_populates="todos")


# refresh_tokens table
class SessionRow(SQLModel, table=True):
    __tablename__ = "refresh_tokens"
    id: str = Field(primary_key=True, max_length=32)
    family_id: str = Field(max_length=32, index=True)
    user_id: int = Field(foreign_key="users.id")
    expiry: datetime
    replaced_at: datetime | None = None
    replaced_by: str | None = Field(default=None, max_length=32)
    created_at: datetime = Field(default_factory=utc_now)

    user: UserRow = Relationship(back_populates="sessions")