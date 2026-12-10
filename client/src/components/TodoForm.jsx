// New todo form
export default function TodoForm({
  title,
  onTitleChange,
  categories,
  categoryId,
  onCategoryChange,
  onSubmit,
}) {
  return (
    <section className="panel create-panel">
      <div className="panel-heading">
        <h2>Add a task</h2>
      </div>
      <form className="row todo-form" onSubmit={onSubmit}>
        <input
          aria-label="Task title"
          placeholder="What needs to get done?"
          value={title}
          onChange={(event) => onTitleChange(event.target.value)}
          maxLength={100}
          pattern=".*\S.*"
          title="Todo cannot be blank"
          required
        />
        <select
          aria-label="Todo category"
          value={categoryId}
          onChange={(event) => onCategoryChange(event.target.value)}
        >
          <option value="">No category</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <button type="submit">Add task</button>
      </form>
    </section>
  );
}
