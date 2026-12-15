from fastapi import HTTPException
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.models import TodoListParams
from app.utils.mysql import CategoryRow, TodoRow, engine

# SQL Alchemy query to list todos based on filters, sorting, and ownership
def list_todos(
    params: TodoListParams,
    user_id: int | None = None,
    include_owner: bool = False,
) -> list[dict]:
    filters = []
    if user_id is not None:
        filters.append(TodoRow.user_id == user_id)
    if params.category_id is not None:
        filters.append(TodoRow.category_id == params.category_id)
    if params.done is not None:
        filters.append(TodoRow.done == params.done)
    if params.search:
        escaped_search = (
            params.search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        filters.append(TodoRow.title.ilike(f"%{escaped_search}%", escape="\\"))

    sort_column = {
        "id": TodoRow.id,
        "created_at": TodoRow.created_at,
        "title": TodoRow.title,
    }[params.sort_by or "id"]
    ordering = sort_column.asc()

    with Session(engine) as db:
        if params.category_id is not None and db.get(CategoryRow, params.category_id) is None:
            raise HTTPException(404, "Category not found")

        statement = select(TodoRow).options(selectinload(TodoRow.category))
        if include_owner:
            statement = statement.options(selectinload(TodoRow.user))
        statement = statement.where(*filters).order_by(ordering)
        if (params.sort_by or "id") != "id":
            statement = statement.order_by(TodoRow.id.asc())

        items = []
        for todo in db.exec(statement).all():
            item = {
                **todo.model_dump(),
                "category_name": todo.category.name if todo.category else None,
            }
            if include_owner:
                item["owner"] = todo.user.username
            items.append(item)

    return items
