// Header with title, logged in user and logout
export default function TodoHeader({ user, onLogout }) {
  const isAdmin = user.role === "admin";

  return (
    <header className="top workspace-header">
      <div>
        <h1>{isAdmin ? "Admin workspace" : "My tasks"}</h1>
        <p className="muted header-caption">
          Welcome back, <strong>{user.username}</strong>
        </p>
      </div>
      <button className="secondary logout-button" onClick={onLogout}>
        Sign out
      </button>
    </header>
  );
}
