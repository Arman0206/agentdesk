import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Users() {
  const [rows, setRows] = useState([]); const [f, setF] = useState({ email: "", name: "", password: "", role: "agent" }); const [err, setErr] = useState(""); const [ok, setOk] = useState("");
  const load = () => api.users().then(setRows).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const add = async (e) => {
    e.preventDefault(); setErr(""); setOk("");
    try { await api.addUser(f); setOk(`Created ${f.email}`); setF({ email: "", name: "", password: "", role: "agent" }); load(); } catch (x) { setErr(x.message); }
  };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <h2>Users</h2>
      <table><thead><tr><th>Email</th><th>Name</th><th>Role</th><th>Tenant</th></tr></thead>
        <tbody>{rows.map((u) => <tr key={u.id}><td>{u.email}</td><td>{u.name}</td><td>{u.role}</td><td>{u.tenant}</td></tr>)}</tbody></table>
      <h3>Add a user to your tenant</h3>
      <form onSubmit={add} className="grid">
        <input type="email" placeholder="Email" value={f.email} onChange={set("email")} required />
        <input placeholder="Name" value={f.name} onChange={set("name")} maxLength={80} />
        <input type="password" placeholder="Password (8+ characters)" value={f.password} onChange={set("password")} minLength={8} required />
        <select value={f.role} onChange={set("role")}><option value="agent">agent</option><option value="admin">admin</option></select>
        <button>Add user</button>
      </form>
      {err && <p className="error">{err}</p>}{ok && <p className="ok">{ok}</p>}
    </>
  );
}
