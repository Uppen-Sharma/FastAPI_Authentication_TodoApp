from fastapi import HTTPException
from sqlmodel import Session, select

from app.utils.mysql import TodoRow, UserRow, engine


# All todos with owners
def all_todos() -> list:
    with Session(engine) as db:
        query = (
            select(TodoRow, UserRow.username)
            .join(UserRow, TodoRow.user_id == UserRow.id)
            .order_by(TodoRow.id)
        )
        return [{**todo.model_dump(), "owner": owner} for todo, owner in db.exec(query).all()]


# Delete any todo
def delete_any_todo(todo_id: int) -> None:
    with Session(engine) as db:
        todo = db.get(TodoRow, todo_id)
        if todo is None:
            raise HTTPException(404, "Todo not found")
        db.delete(todo)
        db.commit()