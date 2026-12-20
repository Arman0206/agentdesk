import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api.js";
import { useAuth } from "../App.jsx";

export default function Login() {
  const { setUser } = useAuth(); const nav = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try { const r = await api.login(email, password); setToken(r.token); setUser(r.user); nav("/"); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="card narrow" onSubmit={submit}>
      <h1>AgentDesk</h1><p className="muted">Sign in to the support console</p>
      <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoFocus /></label>
      <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
      {err && <p className="error">{err}</p>}
      <button disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
    </form>
  );
}
