export default function TodoFilters({
  search,
  onSearchChange,
  status,
  onStatusChange,
  categoryId,
  onCategoryChange,
  categories,
  sortBy,
  onSortByChange,
}) {
  return (
    <section className="todo-browser" aria-label="Todo filters">
      <div className="todo-filters">
        <label className="filter-control">
          <span>Search tasks</span>
          <input
            type="search"
            placeholder="Search by title"
            maxLength={100}
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </label>

        <label className="filter-control">
          <span>Status</span>
          <select
            value={status}
            onChange={(event) => onStatusChange(event.target.value)}
          >
            <option value="all">All statuses</option>
            <option value="false">Pending</option>
            <option value="true">Completed</option>
          </select>
        </label>

        <label className="filter-control">
          <span>Category</span>
          <select
            value={categoryId}
            onChange={(event) => onCategoryChange(event.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>

        <label className="filter-control">
          <span>Sort by</span>
          <select
            value={sortBy}
            onChange={(event) => onSortByChange(event.target.value)}
          >
            <option value="id">Task ID</option>
            <option value="created_at">Created date</option>
            <option value="title">Title</option>
          </select>
        </label>
      </div>
    </section>
  );
}
