import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
const pct = (v) => (v == null ? "n/a" : `${(v * 100).toFixed(1)}%`);

export default function Dashboard() {
  const [m, setM] = useState(null); const [err, setErr] = useState("");
  useEffect(() => { api.metrics().then(setM).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="error">{err}</p>;
  if (!m) return <p className="muted">Loading...</p>;
  const total = m.tickets || 1;
  const cards = [["Tickets (last 500)", m.tickets], ["Auto-send rate", pct(m.auto_send_rate)], ["Escalation rate", pct(m.escalation_rate)],
    ["Human edit rate", pct(m.human_edit_rate)], ["Avg cost / ticket", m.avg_cost_usd == null ? "n/a" : `$${m.avg_cost_usd}`], ["Latency p50 / p95", m.p50_latency_s == null ? "n/a" : `${m.p50_latency_s}s / ${m.p95_latency_s}s`]];
  return (
    <>
      <h2>Dashboard</h2>
      <p>{m.pending_review > 0 || m.open_escalations > 0 ? <Link to="/queue">{m.pending_review} drafts waiting for review, {m.open_escalations} open escalations</Link> : "Nothing waiting for a human."}</p>
      <div className="cards">{cards.map(([k, v]) => <div className="card stat" key={k}><span className="muted">{k}</span><strong>{v}</strong></div>)}</div>
      <h3>Outcomes</h3>
      {Object.entries(m.outcomes).map(([k, v]) => (
        <div className="bar-row" key={k}><span>{k}</span><div className="bar"><i style={{ width: `${(v / total) * 100}%` }} /></div><span>{v}</span></div>
      ))}
      {!m.tickets && <p className="muted">No tickets yet. Create one from "New ticket".</p>}
      <p className="muted">Human edit rate = approved-with-changes / all reviewed drafts. It is the closest signal here to "how often is the AI draft not good enough".</p>
    </>
  );
}
