import { useState } from "react";
import { getPhones, postCompare } from "../services/api.js";
import { fmtINR } from "../utils/format.js";
import DeviceArt from "../components/DeviceArt.jsx";

export default function Compare() {
  const [options, setOptions] = useState([]);
  const [ids, setIds] = useState([null, null, null]);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = (slot) => (e) => {
    const v = e.target.value;
    setIds((cur) => cur.map((x, i) => (i === slot ? (v ? +v : null) : x)));
    if (!options.length) getPhones({ per_page: 60 }).then((r) => setOptions(r.data.items));
  };

  const run = async () => {
    const chosen = ids.filter(Boolean);
    if (chosen.length < 2) return;
    setBusy(true);
    try { const { data } = await postCompare(chosen); setResult(data); }
    finally { setBusy(false); }
  };

  return (
    <div className="space-y-5">
      <div className="card">
        <h3 className="font-bold">⚖️ Compare two or three real variants</h3>
        <p className="mb-3 text-xs text-ink-muted">Side-by-side specs with automatic highlights (★) and a value assessment</p>
        <div className="grid gap-3 sm:grid-cols-3">
          {ids.map((id, i) => (
            <div key={i}>
              <label className="field-label">Variant {i + 1}{i < 2 ? " *" : ""}</label>
              <select className="input" value={id ?? ""} onChange={load(i)} onFocus={() => !options.length && load(0)({ target: { value: "" } })}>
                <option value="">— select a phone —</option>
                {options.map((o) => <option key={o.variant_id} value={o.variant_id}>
                  {o.brand} {o.model_name} ({o.ram_gb}/{o.storage_gb})</option>)}
              </select>
            </div>
          ))}
        </div>
        <button className="btn-grad mt-4" disabled={busy} onClick={run}>{busy ? "Comparing…" : "Compare"}</button>
      </div>

      {result && result.phones && (
        <div className="card overflow-x-auto">
          <div className="mb-4 flex flex-wrap gap-3">
            {result.phones.map((p) => (
              <div key={p.variant_id} className="min-w-[150px] flex-1 rounded-xl border border-white/10 bg-white/[.03] p-3 text-center">
                <DeviceArt brand={p.brand} variantId={p.variant_id} h={120} className="mx-auto" />
                <div className="mt-2 text-sm font-bold">{p.brand} {p.model_name}</div>
                <div className="text-xs text-ink-muted">{fmtINR(p.values.price == null ? null : +p.values.price)}</div>
              </div>))}
          </div>
          <div className="tbl-wrap">
            <table className="w-full min-w-[560px] text-sm">
              <thead><tr className="text-left text-[11px] uppercase tracking-wider text-ink-muted">
                <th className="py-2">Specification</th>
                {result.phones.map((p) => <th key={p.variant_id} className="py-2">{p.brand} {p.model_name}</th>)}
              </tr></thead>
              <tbody>{result.fields.map(({ key, label }) => (
                <tr key={key} className="border-t border-white/10">
                  <td className="py-2 text-ink-muted">{label}</td>
                  {result.phones.map((p) => {
                    const win = result.highlights[key]?.winner === p.variant_id;
                    const val = p.values[key];
                    const shown = key === "price" ? fmtINR(val == null ? null : +val)
                      : key.includes("camera") ? `${val}MP` : key === "charging_watts" ? `${val}W`
                      : key === "refresh_rate_hz" ? `${val}Hz` : key === "brightness_nits" ? `${val} nits`
                      : key === "processor_tier" ? `${val}/8` : String(val ?? "—");
                    return <td key={p.variant_id} className={win ? "win py-2 text-emerald-400 font-bold" : "py-2"}>{shown}{win ? " ★" : ""}</td>;
                  })}
                </tr>))}
              </tbody></table>
          </div>
          {result.better_value && (
            <div className="mt-3"><span className="badge bg-emerald-400/15 text-emerald-300">★ better value: variant {result.better_value.variant_id} — {result.better_value.reason}</span></div>)}
          <p className="mt-2 text-[11px] text-ink-dim">{result.note}</p>
        </div>
      )}
    </div>
  );
}
