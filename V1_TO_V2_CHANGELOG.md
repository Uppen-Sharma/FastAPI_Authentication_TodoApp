# V1 to V2 - Implementation Change Log

## Scope

- **V1 baseline:** commit `577f1d0`
- **V2 implementation:** commit `8c01074`
- **Purpose:** turn the basic todo app into a categorized, searchable, role-aware, transaction-safe application

---

## Phase 1 - Database and ORM relationships

### `server/schema.sql`

- Added `created_at` columns to `users`, `todos`, and `refresh_tokens`.
- Added the `categories` table with `id`, `name`, `user_id`, and `created_at`.
- Added a global unique category-name constraint.
- Added `todos.category_id` as a nullable foreign key.
- Used `ON DELETE CASCADE` for category owner deletion and `ON DELETE SET NULL` for category deletion.
- Changed the seeded Alice account role from `admin` to `client`.

Key table change:

```sql
CREATE TABLE categories (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(50) NOT NULL,
  user_id    INT         NOT NULL,
  created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  UNIQUE KEY uq_category_name (name),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
```

**Why:** links categories and todos while preserving task rows when a category is removed.

### `server/app/utils/mysql.py`

- Added `utc_now()` for UTC timestamps in newly created ORM rows.
- Added `created_at` fields to `UserRow`, `TodoRow`, and `SessionRow`.
- Added `CategoryRow` and its global category-name constraint.
- Added bidirectional `Relationship` fields for users, todos, categories, and sessions.
- Added `TodoRow.category_id` and `TodoRow.category`.

Key relationship code:

```python
todos: list["TodoRow"] = Relationship(back_populates="user")
categories: list["CategoryRow"] = Relationship(back_populates="user")
sessions: list["SessionRow"] = Relationship(back_populates="user")

user: UserRow = Relationship(back_populates="todos")
category: CategoryRow | None = Relationship(back_populates="todos")
```

**Why:** enables ORM navigation and shared relationship loading instead of manual ID-only object handling.

---

## Phase 2 - Category feature

### `server/app/models.py`

- Added `CategoryCreate` with trimmed names and a 50-character maximum.
- Added `category_id: int | None` to `TodoCreate`.
- Updated `TodoUpdate` to support optional `done` and `category_id` values.

Key code:

```python
class CategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=50)

class TodoUpdate(BaseModel):
    done: bool | None = None
    category_id: int | None = None
```

**Why:** validates category names and allows todo completion/category updates independently.

### `server/app/controllers/client_controller.py`

- Added `get_category()` for category existence and 404 handling.
- Added `serialize_todo()` to attach `category_name` to todo responses.
- Added `list_categories()` with todo-count aggregation.
- Added admin-only category creation and deletion.
- Added category validation while creating/updating todos.
- Added `category_id` storage and category-name serialization for todo responses.

Key category-count query:

```python
select(CategoryRow, func.count(TodoRow.id).label("todo_count"))
.outerjoin(TodoRow, join_condition)
.group_by(CategoryRow.id)
.order_by(CategoryRow.id)
```

**Why:** makes categories reusable and gives clients/admins accurate category todo counts.

### `server/app/routes/client.py`

- Added `GET /client/categories`.
- Kept category management inaccessible to clients.

**Why:** clients can choose categories but cannot create or delete shared categories.

### `server/app/routes/admin.py`

- Added `GET /admin/categories`.
- Added `POST /admin/categories`.
- Added `DELETE /admin/categories/{category_id}`.
- Category rename support was not included.

**Why:** restrict category management to administrators.

### `client/src/components/CategoryManager.jsx`

- Added the admin-only category-create/delete component.
- Added a toggleable create form, validation, category chips, and todo counts.
- Kept a compact circular red `×` remove control with tooltip and accessible label.

**Why:** gives admins a compact interface for managing shared categories.

### `client/src/components/TodoForm.jsx`

- Added a category select beside the todo title input.
- Added `No category` as a valid unassigned option.

**Why:** allows users to create categorized or uncategorized tasks.

### `client/src/components/TodoItem.jsx`

- Added category badge rendering:

```jsx
{todo.category_name && <em className="badge">{todo.category_name}</em>}
```

**Why:** shows the assigned category directly on each task.

### `client/src/pages/Todos.jsx`

- Added category loading, create/delete actions, and selected-category state.
- Sent `category_id` during todo creation.
- Refreshed category counts after category or todo mutations.

**Why:** connects category controls to backend category APIs.

---

## Phase 3 - Admin visibility

### `server/app/controllers/admin_controller.py`

- Added `list_users()` with a left outer join and todo count.
- Updated admin todo listing to use shared query logic.
- Preserved users whose todo count is zero.

Key code:

```python
select(
    UserRow.id,
    UserRow.username,
    UserRow.role,
    func.count(TodoRow.id).label("todo_count"),
)
.outerjoin(TodoRow, UserRow.id == TodoRow.user_id)
.group_by(UserRow.id, UserRow.username, UserRow.role)
.order_by(UserRow.id)
```

**Why:** lets the admin UI show every account even when that account has no todos.

### `server/app/routes/admin.py`

- Added `GET /admin/users`.

**Why:** exposes users and todo counts to the admin dashboard.

### `client/src/components/OtherTodos.jsx`

- Changed grouping from todo-derived owner names to the complete user list.
- Added separate states for `No todos yet` and `No matching todos`.

**Why:** prevents users with zero todos or filtered-out todos from disappearing.

### `client/src/pages/Todos.jsx`

- Added admin account loading and user-count state.
- Split todos into the signed-in admin's tasks and every other user's tasks.

**Why:** separates the admin's own work from other users' work.

---

## Phase 4 - Search, filters, sorting, and eager loading

### `server/app/models.py`

- Added `TodoListParams`.
- Added title search, status, category, and sort fields.
- Added `Literal["id", "created_at", "title"]` to restrict sorting.
- Enabled strict rejection of unknown query parameters.

Key code:

```python
class TodoListParams(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    done: bool | None = None
    search: str | None = Field(default=None, max_length=100)
    category_id: int | None = Field(default=None, ge=1)
    sort_by: Literal["id", "created_at", "title"] | None = None
```

**Why:** validates every list/filter/sort input before database querying.

### `server/app/controllers/todo_query.py`

- Added shared filtered todo-query logic for client and admin APIs.
- Added category, status, user-owner, and escaped title-search filters.
- Added allow-listed ascending sorting.
- Added task ID as a deterministic tie-breaker.
- Added eager loading for category and owner relationships.
- Added `category_name` serialization and optional `owner` serialization.

Key eager-loading code:

```python
statement = select(TodoRow).options(selectinload(TodoRow.category))
if include_owner:
    statement = statement.options(selectinload(TodoRow.user))
```

**Why:** centralizes list behavior and avoids relationship/lazy-loading inconsistency.

### `server/app/routes/client.py`

- Updated `GET /client/todos` to accept `TodoListParams`.

**Why:** lets clients search and filter only their own todos.

### `server/app/routes/admin.py`

- Updated `GET /admin/todos` to accept `TodoListParams`.

**Why:** lets admins search/filter/sort all todos and retain owner/category information.

### `client/src/components/TodoFilters.jsx`

- Added title search, status, category, and sort controls.
- Added the `Task ID`, `Created date`, and `Title` sort choices.

**Why:** provides the four requested list controls.

### `client/src/pages/Todos.jsx`

- Added debounced search state using a 250 ms timeout.
- Built search/status/category/sort query parameters with `URLSearchParams`.
- Added loading and filter-aware empty states.
- Reloaded todos, categories, and admin users after mutations.

**Why:** keeps frontend state synchronized with backend filters and mutations.

### Pagination

- No `page`, `limit`, `offset`, or pagination metadata was implemented.
- Every matching todo is returned in a JSON list.

**Why:** pagination was intentionally removed from the active V2 scope.

---

## Phase 5 - Transaction safety

### `server/app/controllers/client_controller.py`

- Added `flush()`, `commit()`, `rollback()`, and `refresh()` to category/todo writes.
- Added `409` handling for duplicate categories.
- Added `500` handling for SQLAlchemy failures.

Key pattern:

```python
try:
    db.flush()
    db.commit()
    db.refresh(row)
except IntegrityError:
    db.rollback()
    raise HTTPException(409, "Category already exists")
except SQLAlchemyError:
    db.rollback()
    raise HTTPException(500, "Could not complete operation")
```

**Why:** sends pending changes to the database safely and prevents partial or stale results.

### `server/app/controllers/admin_controller.py`

- Added rollback handling to admin todo deletion.

**Why:** guarantees failed deletions do not leave a transaction in progress.

### `server/app/controllers/auth_controller.py`

- Updated `save(*rows)` to flush and refresh all persisted rows.
- Added integrity and SQLAlchemy rollback handling.

**Why:** registration and session writes now fail safely instead of partially persisting.

### `server/app/utils/sessions.py`

- Added rollback handling to session-family deletion.
- Added rollback handling to expired-session cleanup.
- Replaced silent cleanup failure with propagated rollback behavior.

**Why:** logout and refresh cleanup now handle database failures explicitly.

---

## UI, theme, and responsiveness

### `client/src/components/TodoHeader.jsx`

- Added role-specific workspace headings.
- Changed `Logout` to `Sign out`.
- Removed the duplicate `ADMIN WORKSPACE` / `PERSONAL WORKSPACE` eyebrow.
- Kept sign-out as a neutral outlined action so it differs from create actions.

**Why:** keeps the header short and gives sign-out a lower visual priority.

### `client/src/components/CategoryManager.jsx` and `client/src/components/TodoForm.jsx`

- Added a shared `.create-action` purple style for New Category, Save, and Add Task.
- Kept category/todo delete controls red with the darker red hover state.

**Why:** create actions share one visual purpose while sign-out and delete actions remain visually distinct.

### `client/src/components/TodoList.jsx`

- Changed the plain todo list into a responsive task panel and task grid.
- Added loading and filter-aware empty states.

**Why:** gives todo results clear structure and responsive sizing.

### `client/src/components/TodoItem.jsx`

- Added category badges.
- Added accessible checkbox and delete labels.
- Added confirm/cancel delete controls.
- Improved completed-task styling.

**Why:** makes task status, category, and deletion clearer and safer.

### `client/src/components/OtherTodos.jsx`

- Added owner cards and task counts.
- Added loading and no-task/no-match states.

**Why:** makes the admin view useful for users with no tasks or filtered tasks.

### `client/src/pages/Login.jsx` and `client/src/pages/Register.jsx`

- Wrapped authentication forms in centered `auth-page` containers.
- Added `auth-card` styling.
- Preserved existing validation, registration success, and API error behavior.

**Why:** aligns login/register presentation with the new dashboard theme.

### `client/src/index.css`

- Added reusable surface, text, border, accent-hover, and focus tokens.
- Added valid top-level responsive breakpoints.
- Added reduced-motion handling.

**Why:** creates consistent light/dark-theme variables and accessibility behavior.

### `client/src/App.css`

- Expanded the 520 px layout into a responsive 1120 px dashboard.
- Added dashboard, workspace, panel, category, chip, filter, task, owner, auth, and danger styles.
- Added desktop, tablet, and mobile layouts.
- Added purple focus/hover styles and red delete styles.

**Why:** gives the V2 app a consistent responsive visual system.

---

## Cleanup

### Removed unused backend features

- Removed aggregate `/admin/analytics` models and controller code.
- Removed `GET /admin/analytics`.
- Removed category-rename model, controller, and route support.

**Why:** retained only APIs used by the current product.

### `.gitignore`

- Added `.env.*` ignoring while keeping `!.env.example`.
- Removed the temporary Changes, tracker, and implementation-document ignore rules now that those local files are no longer part of the workspace setup.

**Why:** keeps secrets/build outputs excluded without hiding temporary project documentation by accident.
