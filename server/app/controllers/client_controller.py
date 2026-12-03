from fastapi import HTTPException
from sqlmodel import Session, select

from app.models import TodoCreate, TodoUpdate, User
from app.utils.mysql import TodoRow, engine


# Check todo ownership
def own_todo(db: Session, todo_id: int, user: User) -> TodoRow:
    todo = db.get(TodoRow, todo_id)
    if todo is None or todo.user_id != user.id:
        raise HTTPException(404, "Todo not found")
    return todo


# List todos
def list_todos(user: User) -> list:
    with Session(engine) as db:
        query = select(TodoRow).where(TodoRow.user_id == user.id).order_by(TodoRow.id)
        return list(db.exec(query).all())


# Add todo
def create_todo(todo_data: TodoCreate, user: User) -> TodoRow:
    todo = TodoRow(user_id=user.id, title=todo_data.title, done=False)
    with Session(engine, expire_on_commit=False) as db:
        db.add(todo)
        db.commit()
    return todo


# Update todo
def update_todo(todo_id: int, todo_data: TodoUpdate, user: User) -> TodoRow:
    with Session(engine, expire_on_commit=False) as db:
        todo = own_todo(db, todo_id, user)
        todo.done = todo_data.done
        db.commit()
    return todo


# Delete todo
def delete_todo(todo_id: int, user: User) -> None:
    with Session(engine) as db:
        db.delete(own_todo(db, todo_id, user))
        db.commit()