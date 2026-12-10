import TodoItem from "./TodoItem";

export default function OtherTodos({ todos, users, onRemove, loading }) {
  return (
    <section className="panel other-todos-panel">
      <div className="panel-heading">
        <h2>Other users&apos; tasks</h2>
        <p className="muted">Tasks are grouped by their owner.</p>
      </div>
      {loading ? (
        <p className="muted empty-owners">Loading matching tasks...</p>
      ) : users.length > 0 ? (
        <div className="owners-grid">
          {users.map((owner) => {
            const ownerTodos = todos.filter(
              (todo) => String(todo.user_id) === String(owner.id),
            );
            return (
              <article key={owner.id} className="owner">
                <h3>{owner.username}</h3>
                <ul className="todos owner-todos">
                  {ownerTodos.map((todo) => (
                    <TodoItem key={todo.id} todo={todo} onRemove={onRemove} />
                  ))}
                  {ownerTodos.length === 0 && (
                    <li className="muted empty">
                      {Number(owner.todo_count) === 0
                        ? "No todos yet."
                        : "No matching todos."}
                    </li>
                  )}
                </ul>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="muted empty-owners">No todos from other users yet.</p>
      )}
    </section>
  );
}
