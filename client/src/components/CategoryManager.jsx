import { useState } from "react";

// Admin-only category manager with toggleable create form
export default function CategoryManager({
  categories,
  onCreate,
  onDelete,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [name, setName] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    const created = await onCreate(trimmed);
    if (created) {
      setName("");
      setIsOpen(false);
    }
  };

  return (
    <div className="categories-box">
      <div className="categories-header">
        <span className="categories-title">Categories</span>
        {!isOpen && (
          <button
            type="button"
            className="secondary create-action small"
            onClick={() => setIsOpen(true)}
          >
            + New Category
          </button>
        )}
      </div>

      {isOpen && (
        <form className="row compact" onSubmit={handleSubmit}>
          <input
            placeholder="Category name (e.g. Work)"
            value={name}
            onChange={(event) => setName(event.target.value)}
            maxLength={50}
            pattern=".*\S.*"
            title="Category cannot be blank"
            autoFocus
            required
          />
          <button type="submit" className="create-action small">
            Save
          </button>
          <button
            type="button"
            className="secondary small"
            onClick={() => {
              setIsOpen(false);
              setName("");
            }}
          >
            Cancel
          </button>
        </form>
      )}

      {categories.length > 0 ? (
        <div className="chips">
          {categories.map((category) => (
            <span key={category.id} className="chip">
              <span>
                {category.name} ({category.todo_count})
              </span>
              <button
                type="button"
                className="chip-del"
                aria-label={`Delete ${category.name}`}
                title={`Delete ${category.name}`}
                onClick={() => onDelete(category.id)}
              >
              </button>
            </span>
          ))}
        </div>
      ) : (
        <p className="muted small-text">No categories yet.</p>
      )}
    </div>
  );
}
