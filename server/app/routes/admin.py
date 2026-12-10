from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.controllers import admin_controller, client_controller
from app.middleware.auth import require_admin
from app.models import (
    CategoryCreate,
    TodoCreate,
    TodoListParams,
    TodoUpdate,
    User,
)

# Admin routes
router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


# List all users
@router.get("/users")
def list_users():
    return admin_controller.list_users()


# List own categories
@router.get("/categories")
def list_categories(user: User = Depends(require_admin)):
    return client_controller.list_categories(user)


# Add own category
@router.post("/categories", status_code=201)
def create_category(category_data: CategoryCreate, user: User = Depends(require_admin)):
    return client_controller.create_category(category_data, user)


# Delete category
@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int):
    client_controller.delete_category(category_id)


# All todos with owners
@router.get("/todos")
def all_todos(
    params: Annotated[TodoListParams, Query()],
):
    return admin_controller.all_todos(params)


# Add own todo
@router.post("/todos", status_code=201)
def create_todo(todo_data: TodoCreate, user: User = Depends(require_admin)):
    return client_controller.create_todo(todo_data, user)


# Update own todo only
@router.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo_data: TodoUpdate, user: User = Depends(require_admin)):
    return client_controller.update_todo(todo_id, todo_data, user)


# Delete any todo
@router.delete("/todos/{todo_id}", status_code=204)
def delete_any_todo(todo_id: int):
    admin_controller.delete_any_todo(todo_id)
