import { useEffect, useState, createContext, useContext } from "react";
import { Routes, Route, NavLink, Navigate, useNavigate } from "react-router-dom";
import { api, getToken, setToken } from "./api.js";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Queue from "./pages/Queue.jsx";
import Ticket from "./pages/Ticket.jsx";
import NewTicket from "./pages/NewTicket.jsx";
import Users from "./pages/Users.jsx";

const Auth = createContext(null);
export const useAuth = () => useContext(Auth);

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(!getToken());
  const nav = useNavigate();
  const logout = () => { setToken(null); setUser(null); nav("/login"); };

  useEffect(() => {
    if (getToken()) api.me().then(setUser).catch(() => setToken(null)).finally(() => setReady(true));
    const onOut = () => { setToken(null); setUser(null); nav("/login"); };
    window.addEventListener("agentdesk:logout", onOut);
    return () => window.removeEventListener("agentdesk:logout", onOut);
  }, []);   // eslint-disable-line

  if (!ready) return <p className="muted pad">Loading...</p>;
  if (!user) return (
    <Auth.Provider value={{ user, setUser, logout }}>
      <Routes><Route path="/login" element={<Login />} /><Route path="*" element={<Navigate to="/login" replace />} /></Routes>
    </Auth.Provider>
  );
  return (
    <Auth.Provider value={{ user, setUser, logout }}>
      <header className="top">
        <strong>AgentDesk</strong>
        <nav>
          <NavLink to="/">Dashboard</NavLink><NavLink to="/queue">Review queue</NavLink><NavLink to="/new">New ticket</NavLink>
          {user.role === "admin" && <NavLink to="/users">Users</NavLink>}
        </nav>
        <span className="who">{user.email} <em>({user.role}, {user.tenant})</em> <button className="link" onClick={logout}>Sign out</button></span>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Dashboard />} /><Route path="/queue" element={<Queue />} />
          <Route path="/tickets/:id" element={<Ticket />} /><Route path="/new" element={<NewTicket />} />
          <Route path="/users" element={user.role === "admin" ? <Users /> : <Navigate to="/" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </Auth.Provider>
  );
}
