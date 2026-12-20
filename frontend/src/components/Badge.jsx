const COLORS = { auto_send: "green", auto_sent: "green", approved: "green", approved_edited: "blue", resolved: "green", needs_review: "amber", pending_review: "amber",
  escalated: "red", rejected: "grey", dropped: "grey" };
export default function Badge({ value }) { return <span className={`badge ${COLORS[value] || "grey"}`}>{String(value).replace("_", " ")}</span>; }
