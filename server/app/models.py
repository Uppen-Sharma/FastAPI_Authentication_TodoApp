from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# rules
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=128)


# User without password
class User(BaseModel):
    id: int
    username: str
    role: str = "client"


# Login response
class AuthResponse(BaseModel):
    access_token: str
    user: User


# category name check
class CategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50)


# todo title check
class TodoCreate(BaseModel):
    # Trim spaces
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=100)
    category_id: int | None = None


# Tick todo or reassign category
class TodoUpdate(BaseModel):
    done: bool | None = None
    # New category_id for the todo, can be null to remove category
    category_id: int | None = None


# Todo listing filters and sorting
class TodoListParams(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    done: bool | None = None
    search: str | None = Field(default=None, max_length=100)
    category_id: int | None = Field(default=None, ge=1)
    sort_by: Literal["id", "created_at", "title"] | None = None
