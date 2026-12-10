import TodoItem from "./TodoItem";

// Own todos
export default function TodoList({
  todos,
  onToggle,
  onRemove,
  loading,
  emptyMessage,
}) {
  return (
    <section className="panel tasks-panel">
      <div className="panel-heading">
        <h2>Your tasks</h2>
      </div>
      <ul className="todos todo-grid">
        {loading ? (
          <li className="muted empty">Loading tasks...</li>
        ) : todos.length > 0 ? (
          todos.map((todo) => (
            <TodoItem key={todo.id} todo={todo} onToggle={onToggle} onRemove={onRemove} />
          ))
        ) : (
          <li className="muted empty">
            {emptyMessage || "You’re all caught up. Add a task to get started."}
          </li>
        )}
      </ul>
    </section>
  );
}
