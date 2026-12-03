import useApi from "../hooks/useApi.js";
import { getPredictions } from "../services/api.js";

export default function History() {
  const { data, loading, error } = useApi(() => getPredictions(50), []);
  if (loading) return <p className="text-ink-muted">Loading prediction history from the database…</p>;
  if (error) return <div className="card">Backend unreachable. ({error.message})</div>;
  const items = data.items;

  return (
    <div className="card overflow-x-auto">
      <h3 className="mb-1 font-bold">🕘 Saved predictions (prediction_history table)</h3>
      <p className="mb-3 text-xs text-ink-muted">Every saved prediction stores its inputs, class, model and probabilities</p>
      {items.length === 0 ? <div className="empty">No saved predictions yet — run the AI Price Predictor with “Predict & save”.</div> : (
        <table className="w-full min-w-[640px] text-sm">
          <thead><tr className="text-left text-[11px] uppercase tracking-wider text-ink-muted">
            <th className="py-2">#</th><th>When</th><th>Input summary</th><th>Predicted class</th>
            <th>Model</th><th>Top probability</th></tr></thead>
          <tbody>{items.map((h, i) => (
            <tr key={h.prediction_id} className="border-t border-white/10">
              <td className="py-2">{i + 1}</td>
              <td className="text-ink-muted">{(h.created_at || "").slice(0, 16)}</td>
              <td>{h.input_features.ram_gb}GB/{h.input_features.storage_gb}GB · {h.input_features.battery_mah}mAh · tier {h.input_features.processor_tier}</td>
              <td><span className="badge bg-accent/20 text-violet-200">{h.predicted_category}</span></td>
              <td className="text-ink-muted">{h.model_name}</td>
              <td className="num">{h.prediction_probability ? Math.max(...Object.values(h.prediction_probability).map((v) => v * 100)).toFixed(1) + "%" : "—"}</td>
            </tr>))}</tbody></table>
      )}
    </div>
  );
}
