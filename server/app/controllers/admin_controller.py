from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from app.controllers.todo_query import list_todos as query_todos
from app.models import TodoListParams
from app.utils.mysql import TodoRow, UserRow, engine


# List all users with their todo counts
def list_users() -> list[dict]:
    with Session(engine) as db:
        users = db.exec(
            select(
                UserRow.id,
                UserRow.username,
                UserRow.role,
                func.count(TodoRow.id).label("todo_count"),
            )
            .outerjoin(TodoRow, UserRow.id == TodoRow.user_id)
            .group_by(UserRow.id, UserRow.username, UserRow.role)
            .order_by(UserRow.id)
        ).all()
        return [
            {
                "id": user_id,
                "username": username,
                "role": role,
                "todo_count": todo_count,
            }
            for user_id, username, role, todo_count in users
        ]


# All todos with owners and categories
def all_todos(params: TodoListParams) -> list[dict]:
    return query_todos(params=params, include_owner=True)


# Delete any todo
def delete_any_todo(todo_id: int) -> None:
    with Session(engine) as db:
        todo = db.get(TodoRow, todo_id)
        if todo is None:
            raise HTTPException(404, "Todo not found")
        db.delete(todo)
        try:
            db.flush()
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not delete todo")