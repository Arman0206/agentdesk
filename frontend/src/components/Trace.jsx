// Per-agent latency from the run's metrics (seconds per node) as proportional bars.
export default function Trace({ metrics }) {
  const nodes = Object.entries(metrics?.per_node_latency_s || {});
  const max = Math.max(...nodes.map(([, v]) => v), 0.0001);
  return (
    <div>
      <p className="muted">{metrics?.llm_calls ?? 0} LLM calls | {(metrics?.prompt_tokens ?? 0) + (metrics?.completion_tokens ?? 0)} tokens | ${metrics?.cost_usd ?? 0} | {metrics?.total_latency_s ?? 0}s total</p>
      {nodes.map(([name, sec]) => (
        <div className="bar-row" key={name}><span>{name}</span><div className="bar"><i style={{ width: `${Math.max((sec / max) * 100, 1)}%` }} /></div><span>{sec}s</span></div>
      ))}
    </div>
  );
}
