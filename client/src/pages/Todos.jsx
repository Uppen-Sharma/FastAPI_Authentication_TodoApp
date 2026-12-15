import { useEffect, useState } from "react";
import { api, logout } from "../api";
import CategoryManager from "../components/CategoryManager";
import OtherTodos from "../components/OtherTodos";
import TodoFilters from "../components/TodoFilters";
import TodoForm from "../components/TodoForm";
import TodoHeader from "../components/TodoHeader";
import TodoList from "../components/TodoList";

// Todo page
export default function Todos({ user, onLogout }) {
  const isAdmin = user.role === "admin";
  // Routes by role
  const basePath = isAdmin ? "/admin" : "/client";
  const todosPath = `${basePath}/todos`;
  const categoriesPath = `${basePath}/categories`;
  // State for todos, categories, users, and form inputs
  const [allTodos, setAllTodos] = useState([]);
  const [categories, setCategories] = useState([]);
  const [users, setUsers] = useState([]);
  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");

  // Error state for the page
  const [error, setError] = useState("");
  const [todosError, setTodosError] = useState("");

  // Filters and sorting
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sortBy, setSortBy] = useState("id");

  // Loading state for todos
  const [todosLoading, setTodosLoading] = useState(true);

  // Refresh key to trigger re-fetching of todos
  const [refreshKey, setRefreshKey] = useState(0);

  // The admin endpoint includes everyone's tasks; keep the own-task and shared views separate.
  const todos = allTodos.filter((todo) => todo.user_id === user.id);
  const otherTodos = isAdmin
    ? allTodos.filter((todo) => todo.user_id !== user.id)
    : [];
  const otherUsers = users.filter(
    (otherUser) => String(otherUser.id) !== String(user.id),
  );

  // Load categories and, for admins, all accounts and their todo counts.
  useEffect(() => {
    let active = true;
    Promise.all([
      api(categoriesPath),
      isAdmin ? api("/admin/users") : Promise.resolve([]),
    ])
      .then(([categoriesData, usersData]) => {
        if (!active) return;
        setCategories(categoriesData);
        setUsers(usersData);
      })
      .catch((requestError) => setError(requestError.message));

    return () => {
      active = false;
    };
  }, [todosPath, categoriesPath, isAdmin]);

  // Debounce search input to avoid excessive API calls
  useEffect(() => {
    const timeout = window.setTimeout(() => setSearch(searchInput.trim()), 250);
    return () => window.clearTimeout(timeout);
  }, [searchInput]);

  // Fetch matching todos whenever a filter changes.
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({ sort_by: sortBy });
    if (search) params.set("search", search);
    if (status !== "all") params.set("done", status);
    if (categoryFilter) params.set("category_id", categoryFilter);

    api(`${todosPath}?${params.toString()}`)
      .then((data) => {
        if (!active) return;
        setAllTodos(data);
        setTodosError("");
      })
      .catch((requestError) => {
        if (active) setTodosError(requestError.message);
      })
      .finally(() => {
        if (active) setTodosLoading(false);
      });

    return () => {
      active = false;
    };
  }, [todosPath, status, categoryFilter, sortBy, search, refreshKey]);

  // Run action and reload
  const runAndReload = async (action) => {
    setError("");
    try {
      await action();
      setTodosLoading(true);
      setRefreshKey((current) => current + 1);
      const [categoriesData, usersData] = await Promise.all([
        api(categoriesPath),
        isAdmin ? api("/admin/users") : Promise.resolve([]),
      ]);
      setCategories(categoriesData);
      if (isAdmin) setUsers(usersData);
      return true;
    } catch (requestError) {
      setError(requestError.message);
      return false;
    }
  };

  // Add todo
  const addTodo = async (event) => {
    event.preventDefault();
    await runAndReload(async () => {
      await api(todosPath, {
        method: "POST",
        body: JSON.stringify({
          title,
          category_id: categoryId ? Number(categoryId) : null,
        }),
      });
      // Clear only after it is saved
      setTitle("");
    });
  };

  // Add category
  const addCategory = (name) =>
    runAndReload(() =>
      api(categoriesPath, {
        method: "POST",
        body: JSON.stringify({ name }),
      }),
    );

  // Delete category
  const deleteCategory = (id) =>
    runAndReload(async () => {
      await api(`${categoriesPath}/${id}`, { method: "DELETE" });
      if (String(id) === categoryId) setCategoryId("");
      if (String(id) === categoryFilter) setCategoryFilter("");
    });

  // Tick todo
  const toggleTodo = (todo) =>
    runAndReload(() =>
      api(`${todosPath}/${todo.id}`, {
        method: "PUT",
        body: JSON.stringify({ done: !todo.done }),
      }),
    );

  // Delete todo
  const deleteTodo = (todoId) =>
    runAndReload(() => api(`${todosPath}/${todoId}`, { method: "DELETE" }));

  // Logout
  const onLogoutClick = async () => {
    setError("");
    try {
      await logout();
      onLogout();
    } catch {
      setError("Could not log out, please try again");
    }
  };

  const todoForm = (
    <TodoForm
      title={title}
      onTitleChange={setTitle}
      categories={categories}
      categoryId={categoryId}
      onCategoryChange={setCategoryId}
      onSubmit={addTodo}
    />
  );

  return (
    <main className={`card dashboard-card${isAdmin ? " admin-card" : ""}`}>
      <TodoHeader user={user} onLogout={onLogoutClick} />
      {error && <p className="error">{error}</p>}

      {isAdmin && (
        <div className="admin-create-grid">
          <CategoryManager
            categories={categories}
            onCreate={addCategory}
            onDelete={deleteCategory}
          />
          {todoForm}
        </div>
      )}

      {!isAdmin && todoForm}
      {todosError && <p className="error">{todosError}</p>}
      <TodoFilters
        search={searchInput}
        onSearchChange={(value) => {
          setSearchInput(value);
          setTodosLoading(true);
        }}
        status={status}
        onStatusChange={(value) => {
          setStatus(value);
          setTodosLoading(true);
        }}
        categoryId={categoryFilter}
        onCategoryChange={(value) => {
          setCategoryFilter(value);
          setTodosLoading(true);
        }}
        categories={categories}
        sortBy={sortBy}
        onSortByChange={(value) => {
          setSortBy(value);
          setTodosLoading(true);
        }}
      />
      <TodoList
        todos={todos}
        onToggle={toggleTodo}
        onRemove={deleteTodo}
        loading={todosLoading}
        emptyMessage={
          search || status !== "all" || categoryFilter
            ? "No tasks match the selected filters."
            : "No tasks yet. Add one above to get started."
        }
      />
      {isAdmin && (
        <OtherTodos
          todos={otherTodos}
          users={otherUsers}
          onRemove={deleteTodo}
          loading={todosLoading}
        />
      )}
    </main>
  );
}
