const KEY = "agentdesk.token";
export const getToken = () => sessionStorage.getItem(KEY);          // sessionStorage: cleared when the tab closes
export const setToken = (t) => (t ? sessionStorage.setItem(KEY, t) : sessionStorage.removeItem(KEY));

async function call(path, { method = "GET", body } = {}) {
  const token = getToken();
  const res = await fetch(path, {
    method, body: body ? JSON.stringify(body) : undefined,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
  });
  const data = await res.json().catch(() => null);
  if (res.status === 401 && path !== "/auth/login") window.dispatchEvent(new Event("agentdesk:logout"));
  if (!res.ok) {
    const d = data?.detail;
    throw new Error(Array.isArray(d) ? d.map((x) => x.msg).join("; ") : d || `Request failed (${res.status})`);
  }
  return data;
}
export const api = {
  login: (email, password) => call("/auth/login", { method: "POST", body: { email, password } }),
  me: () => call("/auth/me"),
  tickets: (status) => call(`/console/tickets${status ? `?status=${status}` : ""}`),
  ticket: (id) => call(`/console/tickets/${id}`),
  createTicket: (ticket, customer_id) => call("/console/tickets", { method: "POST", body: { ticket, customer_id: customer_id || null } }),
  review: (id, action, reply, note) => call(`/console/tickets/${id}/review`, { method: "POST", body: { action, reply, note } }),
  metrics: () => call("/console/metrics"),
  users: () => call("/console/users"),
  addUser: (u) => call("/console/users", { method: "POST", body: u }),
};
