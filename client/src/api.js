const API_URL = import.meta.env.VITE_API_URL;

// memory only
let accessToken = null;

// Sync between tabs
const authChannel = new BroadcastChannel("auth");

// Listen to other tabs
export function onAuthChange(callback) {
  authChannel.onmessage = callback;
  return () => {
    authChannel.onmessage = null;
  };
}

// Add token and cookie to fetch request
function send(path, options = {}) {
  const isJson = typeof options.body === "string";
  return fetch(`${API_URL}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      ...(isJson ? { "Content-Type": "application/json" } : {}),
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
  });
}

// Reads the error message
async function errorMessage(response) {
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;

  // Validation errors come as a list
  const issue = body?.detail?.[0];
  if (!issue) return `Error ${response.status}`;
  const name = String(issue.loc.at(-1));
  const field = name.charAt(0).toUpperCase() + name.slice(1);
  if (issue.type === "string_pattern_mismatch") {
    return `${field} can only use letters, numbers and _`;
  }
  return issue.msg.replace("String", field);
}

// Error with the status code
function statusError(message, status) {
  return Object.assign(new Error(message), { status });
}

// One refresh at a time
let refreshing = null;
//queue refresh requests to avoid multiple refreshes at the same time
// Get new tokens / new refresh token assigned to memory
function refresh() {
  refreshing ??= send("/auth/refresh", { method: "POST" })
    .then(async (response) => {
      if (!response.ok) {
        throw statusError(await errorMessage(response), response.status);
      }
      const data = await response.json();
      if (!data) throw statusError("Not Logged in", 401);
      accessToken = data.access_token;
      return data;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

// On 401, refresh and retry
export async function api(path, options = {}) {
  let response = await send(path, options);

  if (response.status === 401 && accessToken) {
    try {
      await refresh();
    } catch (error) {
      // Stay logged in if the server or database is down
      if (error.status !== 401) throw error;
      accessToken = null;
      window.location.assign("/login");
      throw new Error("Session expired", { cause: error });
    }
    response = await send(path, options);
  }

  if (!response.ok) throw new Error(await errorMessage(response));
  return response.status === 204 ? undefined : response.json();
}

// Login route
export async function login(username, password) {
  const data = await api("/auth/login", {
    method: "POST",
    body: new URLSearchParams({ username, password }),
  });
  accessToken = data.access_token;
  authChannel.postMessage("login");
  return data.user;
}

// Register route
export function register(username, password) {
  return api("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

// Refresh/restore session route
export async function restoreSession() {
  return (await refresh()).user;
}

// Logout route
export async function logout() {
  // Clear the token only after the session is ended
  await api("/auth/logout", { method: "POST" });
  accessToken = null;
  authChannel.postMessage("logout");
}
