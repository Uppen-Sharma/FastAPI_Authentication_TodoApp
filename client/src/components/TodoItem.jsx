import { useState } from "react";

// Checkbox disabled for users without onToggle prop
export default function TodoItem({ todo, onToggle, onRemove }) {
  // Waiting for delete confirmation
  const [confirming, setConfirming] = useState(false);

  // Confirm delete
  const onConfirm = () => {
    setConfirming(false);
    onRemove(todo.id);
  };

  return (
    <li className={`todo-item${todo.done ? " done" : ""}`}>
      <input
        type="checkbox"
        checked={todo.done}
        onChange={onToggle && (() => onToggle(todo))}
        disabled={!onToggle}
        aria-label={`Mark ${todo.title} ${todo.done ? "incomplete" : "complete"}`}
      />
      <span className="todo-title">{todo.title}</span>
      {todo.category_name && <em className="badge">{todo.category_name}</em>}
      {confirming ? (
        <div className="confirm">
          <button type="button" className="danger solid" onClick={onConfirm}>
            Confirm
          </button>
          <button
            type="button"
            className="secondary small"
            onClick={() => setConfirming(false)}
          >
            Cancel
          </button>
        </div>
      ) : (
        <button
          type="button"
          className="danger"
          aria-label={`Delete ${todo.title}`}
          onClick={() => setConfirming(true)}
        >
          Delete
        </button>
      )}
    </li>
  );
}
