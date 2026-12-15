from fastapi import HTTPException
from sqlalchemy import and_, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlmodel import Session, select

from app.controllers.todo_query import list_todos as query_todos
from app.models import (
    CategoryCreate,
    TodoCreate,
    TodoListParams,
    TodoUpdate,
    User,
)
from app.utils.mysql import CategoryRow, TodoRow, engine


def serialize_todo(todo: TodoRow) -> dict:
    """Return todo fields along with its category name."""
    return {
        **todo.model_dump(),
        "category_name": todo.category.name if todo.category else None,
    }


# Check todo ownership
def own_todo(db: Session, todo_id: int, user: User) -> TodoRow:
    todo = db.get(TodoRow, todo_id)
    if todo is None or todo.user_id != user.id:
        raise HTTPException(404, "Todo not found")
    return todo

# New functions for category

# Fetch shared category
def get_category(db: Session, category_id: int) -> CategoryRow:
    category = db.get(CategoryRow, category_id)
    if category is None:
        raise HTTPException(404, "Category not found")
    return category


# List categories with todo counts
def list_categories(user: User) -> list[dict]:
    # Join condition depends on user role: admin sees all todos, client sees only their own
    join_condition = (
        CategoryRow.id == TodoRow.category_id
        if user.role == "admin"
        # and_ used to combine multiple conditions in SQLAlchemy queries
        else and_(CategoryRow.id == TodoRow.category_id, TodoRow.user_id == user.id)
    )
    # Left outer join preserves categories with no todos,todo_count is 0 for those categories
    with Session(engine) as db:
        query = (
            select(CategoryRow, func.count(TodoRow.id).label("todo_count"))
            .outerjoin(TodoRow, join_condition)
            .group_by(CategoryRow.id)
            #basically asc ordering by category id, so categories are returned in the order they were created
            .order_by(CategoryRow.id)
        )
        return [
            # Unpack the category fields and add the todo_count to the dictionary
            {**category.model_dump(), "todo_count": todo_count}
            for category, todo_count in db.exec(query).all()
        ]


# Create category (admin only via admin routes)
def create_category(category_data: CategoryCreate, user: User) -> CategoryRow:
    category = CategoryRow(user_id=user.id, name=category_data.name)
    with Session(engine, expire_on_commit=False) as db:
        db.add(category)
        try:
            db.flush()
            db.commit()
            db.refresh(category)
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Category already exists")
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not create category")
    return category


# Delete category (admin only via admin routes)
def delete_category(category_id: int) -> None:
    with Session(engine) as db:
        db.delete(get_category(db, category_id))
        try:
            db.flush()
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not delete category")


# List todos
def list_todos(user: User, params: TodoListParams) -> list[dict]:
    return query_todos(params=params, user_id=user.id)


# Add todo
def create_todo(todo_data: TodoCreate, user: User) -> dict:
    with Session(engine, expire_on_commit=False) as db:
        category_name = None
        if todo_data.category_id is not None:
            category = get_category(db, todo_data.category_id)
            category_name = category.name
        todo = TodoRow(
            user_id=user.id,
            title=todo_data.title,
            category_id=todo_data.category_id,
            done=False,
        )
        db.add(todo)
        try:
            db.flush()
            db.commit()
            db.refresh(todo)
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not create todo")
        return {**todo.model_dump(), "category_name": category_name}


# Update todo
def update_todo(todo_id: int, todo_data: TodoUpdate, user: User) -> dict:
    with Session(engine, expire_on_commit=False) as db:
        todo = own_todo(db, todo_id, user)
        if "done" in todo_data.model_fields_set and todo_data.done is not None:
            todo.done = todo_data.done
        if "category_id" in todo_data.model_fields_set:
            if todo_data.category_id is not None:
                get_category(db, todo_data.category_id)
            todo.category_id = todo_data.category_id
        try:
            db.flush()
            db.commit()
            db.refresh(todo)
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not update todo")
        return serialize_todo(todo)


# Delete todo
def delete_todo(todo_id: int, user: User) -> None:
    with Session(engine) as db:
        db.delete(own_todo(db, todo_id, user))
        try:
            db.flush()
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(500, "Could not delete todo")