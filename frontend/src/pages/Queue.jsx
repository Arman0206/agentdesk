import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import Badge from "../components/Badge.jsx";
const TABS = [["pending_review", "Drafts to review"], ["escalated", "Escalations"], ["", "All tickets"]];

export default function Queue() {
  const [tab, setTab] = useState("pending_review"); const [rows, setRows] = useState(null); const [err, setErr] = useState("");
  useEffect(() => { setRows(null); api.tickets(tab).then(setRows).catch((e) => setErr(e.message)); }, [tab]);
  return (
    <>
      <h2>Review queue</h2>
      <div className="tabs">{TABS.map(([k, label]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{label}</button>)}</div>
      {err && <p className="error">{err}</p>}
      {!rows ? <p className="muted">Loading...</p> : rows.length === 0 ? <p className="muted">Nothing here.</p> : (
        <table>
          <thead><tr><th>When (UTC)</th><th>Ticket</th><th>Intent</th><th>Outcome</th><th>Status</th></tr></thead>
          <tbody>{rows.map((t) => (
            <tr key={t.id}>
              <td>{t.created_at.replace("T", " ").slice(0, 16)}</td>
              <td><Link to={`/tickets/${t.id}`}>{t.ticket.slice(0, 80)}{t.ticket.length > 80 ? "..." : ""}</Link></td>
              <td>{t.intent || "-"}</td><td><Badge value={t.outcome} /></td><td><Badge value={t.status} /></td>
            </tr>))}</tbody>
        </table>
      )}
    </>
  );
}
