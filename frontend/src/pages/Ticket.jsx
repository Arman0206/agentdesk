import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../api.js";
import Badge from "../components/Badge.jsx";
import Trace from "../components/Trace.jsx";

export default function Ticket() {
  const { id } = useParams();
  const [t, setT] = useState(null); const [reply, setReply] = useState(""); const [note, setNote] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const load = () => api.ticket(id).then((x) => { setT(x); setReply(x.status === "pending_review" ? x.draft_reply : x.final_reply); }).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, [id]);   // eslint-disable-line
  const act = async (action) => {
    setBusy(true); setErr("");
    try { const x = await api.review(id, action, reply, note); setT(x); setReply(x.final_reply); } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  if (!t) return err ? <p className="error">{err}</p> : <p className="muted">Loading...</p>;
  const cited = [...new Set([...(t.draft_reply || "").matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1]) - 1))].filter((i) => t.citations[i]);
  const sources = cited.length ? cited.map((i) => t.citations[i]) : t.citations;
  const pending = t.status === "pending_review", escalated = t.status === "escalated";
  return (
    <>
      <p><Link to="/queue">&larr; Review queue</Link></p>
      <h2>Ticket <Badge value={t.outcome} /> <Badge value={t.status} /></h2>
      <div className="card"><span className="muted">Customer {t.customer_id || "(none)"} | intent {t.intent || "-"} | created by {t.created_by}</span><p className="ticket">{t.ticket}</p></div>
      {t.reasons.length > 0 && <p>Why: {t.reasons.map((r) => <code key={r} className="chip">{r}</code>)}</p>}

      <h3>{pending ? "AI draft (edit before sending if needed)" : escalated ? "Your reply" : "Final reply"}</h3>
      {pending || escalated ? (
        <>
          <textarea rows={7} value={reply} onChange={(e) => setReply(e.target.value)} placeholder={escalated ? "No AI draft: it was escalated. Write the reply here." : ""} />
          <input placeholder="Note (optional)" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
          <div className="row">
            {pending && <><button disabled={busy || reply !== t.draft_reply} onClick={() => act("approve")}>Approve as written</button>
              <button disabled={busy || !reply.trim() || reply === t.draft_reply} onClick={() => act("edit")}>Send edited version</button></>}
            {escalated && <button disabled={busy || !reply.trim()} onClick={() => act("resolve")}>Resolve with this reply</button>}
            <button className="danger" disabled={busy} onClick={() => act("reject")}>Reject / close</button>
          </div>
        </>
      ) : <div className="card"><p className="ticket">{t.final_reply || "(no reply was sent)"}</p>
        {t.reviewed_by && <span className="muted">{t.review_action} by {t.reviewed_by} at {t.reviewed_at.replace("T", " ")}{t.review_note ? ` | note: ${t.review_note}` : ""}</span>}</div>}
      {err && <p className="error">{err}</p>}

      {sources.length > 0 && <><h3>{cited.length ? "Sources the draft cites" : "Passages retrieved (the reply cites none)"}</h3><ul>{sources.map((c) => <li key={c.id}>{c.source}{c.section ? ` > ${c.section}` : ""}</li>)}</ul></>}
      <h3>Agent trace</h3><Trace metrics={t.metrics} />
    </>
  );
}
