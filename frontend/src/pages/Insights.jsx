import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from "recharts";
import useApi from "../hooks/useApi.js";
import { getMetrics } from "../services/api.js";
import { CLASS_LABELS, CLASS_COLORS } from "../utils/format.js";

const PRETTY = { logistic_regression: "Logistic Regression", knn: "KNN", svm: "SVM",
  random_forest: "Random Forest", decision_tree: "Decision Tree" };

export default function Insights() {
  const { data, loading, error } = useApi(getMetrics, []);
  if (loading) return <p className="text-ink-muted">Loading real evaluation metrics…</p>;
  if (error) return <div className="card">Metrics unavailable — run <code>python3 ml/train.py</code>. ({error.message})</div>;
  const { results, selected_model: sel, eda_stats: eda } = data;
  const chart = (dataKey, label) => (
    <ResponsiveContainer width="100%" height={230}>
      <BarChart data={Object.entries(results).map(([k, v]) => ({ name: PRETTY[k], value: v[dataKey] }))}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
        <XAxis dataKey="name" tick={{ fill: "#9aa5d1", fontSize: 10 }} />
        <YAxis domain={[0, 1]} tick={{ fill: "#9aa5d1", fontSize: 10 }} />
        <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
        <Bar dataKey="value" name={label} fill="#8b5cf6" radius={[5, 5, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
  const cm = results[sel].confusion_matrix;

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-sky-400/40 bg-sky-400/10 px-4 py-3 text-[13px] text-sky-200">
        Every number comes from the real training run (GroupShuffleSplit by phone model, GridSearchCV
        tuning) — no metric is hardcoded or estimated.
      </div>
      <div className="card overflow-x-auto">
        <h3 className="mb-3 font-bold">📋 Model comparison — held-out group split</h3>
        <table className="w-full min-w-[640px] text-sm">
          <thead><tr className="text-left text-[11px] uppercase tracking-wider text-ink-muted">
            <th className="py-2">Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1 (macro)</th>
            <th>CV F1</th><th>Train time</th><th>Selected</th></tr></thead>
          <tbody>{Object.entries(results).sort((a, b) => b[1].f1_macro - a[1].f1_macro).map(([k, r]) => (
            <tr key={k} className="border-t border-white/10">
              <td className="py-2 font-bold">{PRETTY[k]}</td>
              <td>{(r.accuracy * 100).toFixed(1)}%</td><td>{(r.precision_macro * 100).toFixed(1)}%</td>
              <td>{(r.recall_macro * 100).toFixed(1)}%</td><td>{(r.f1_macro * 100).toFixed(1)}%</td>
              <td>{(r.cv_f1_macro_mean * 100).toFixed(1)}%</td><td>{r.train_time_seconds.toFixed(1)}s</td>
              <td>{k === sel && <span className="badge bg-emerald-400/15 text-emerald-300">★ deployed</span>}</td>
            </tr>))}</tbody></table>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card"><h3 className="mb-2 font-bold">📊 Macro F1 by model</h3>{chart("f1_macro", "F1 (macro)")}</div>
        <div className="card"><h3 className="mb-2 font-bold">📊 Accuracy by model</h3>{chart("accuracy", "Accuracy")}</div>
        <div className="card overflow-x-auto">
          <h3 className="mb-2 font-bold">🧭 Confusion matrix — {PRETTY[sel]}</h3>
          <table className="w-full text-xs"><tbody>
            {cm.map((row, i) => (
              <tr key={i}><td className="pr-2 text-ink-muted">C{i}</td>
                {row.map((v, j) => <td key={j} className="p-1">
                  <div className={`rounded-md py-2 text-center font-bold ${i === j ? "bg-accent/60" : "bg-red-400/20"}`}>{v || "·"}</div></td>)}
              </tr>))}
          </tbody></table>
        </div>
        <div className="card">
          <h3 className="mb-2 font-bold">🧮 Dataset distribution (variants per class)</h3>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={Object.entries(eda.class_distribution).map(([label, n]) => ({ name: label.replace("₹", ""), variants: n }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
              <XAxis dataKey="name" tick={{ fill: "#9aa5d1", fontSize: 9 }} />
              <YAxis tick={{ fill: "#9aa5d1", fontSize: 10 }} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
              <Bar dataKey="variants" radius={[5, 5, 0, 0]}>
                {Object.keys(eda.class_distribution).map((_, i) => <Cell key={i} fill={CLASS_COLORS[i]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3 className="mb-2 font-bold">🧮 Mean RAM vs price category</h3>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={Object.entries(eda.ram_by_class).map(([label, v]) => ({ name: label.replace("₹", "").slice(0, 6), ram: +v.mean_ram.toFixed(2) }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
              <XAxis dataKey="name" tick={{ fill: "#9aa5d1", fontSize: 9 }} />
              <YAxis tick={{ fill: "#9aa5d1", fontSize: 10 }} />
              <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
              <Bar dataKey="ram" fill="#3b82f6" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3 className="mb-2 font-bold">🧮 Mean battery vs price category</h3>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={Object.entries(eda.ram_by_class).map(([label, v]) => ({ name: label.replace("₹", "").slice(0, 6), mah: Math.round(v.mean_battery) }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
              <XAxis dataKey="name" tick={{ fill: "#9aa5d1", fontSize: 9 }} />
              <YAxis tick={{ fill: "#9aa5d1", fontSize: 10 }} />
              <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
              <Bar dataKey="mah" fill="#06b6d4" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      <p className="text-[11px] text-ink-dim">
        Split: {eda.train_test_split.train_rows} train / {eda.train_test_split.test_rows} test rows grouped by
        phone model · macro averages · selected model: <b>{PRETTY[sel]}</b>.
      </p>
    </div>
  );
}
