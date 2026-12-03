import { useState } from "react";
import { postRecommend, getRecommendCategories } from "../services/api.js";
import PhoneCard from "../components/PhoneCard.jsx";
import DeviceArt from "../components/DeviceArt.jsx";
import useApi from "../hooks/useApi.js";

export default function Recommendations() {
  const categories = useApi(getRecommendCategories, []);
  const [prefs, setPrefs] = useState({ max_budget: 25000, min_ram: 6, min_storage: 128,
    min_battery: 4500, prefer_5g: true });
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setPrefs({ ...prefs, [k]: e.target.type === "number" || !isNaN(+e.target.value) && e.target.type !== "checkbox" ? +e.target.value : e.target.checked ?? e.target.value });

  const run = async () => {
    setBusy(true);
    try { const { data } = await postRecommend(prefs); setResult(data); }
    finally { setBusy(false); }
  };

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-sky-400/40 bg-sky-400/10 px-4 py-3 text-[13px] text-sky-200">
        Match percentage expresses <b>preference fit</b> — not an objective quality score.
        Mandatory filters use only real catalogue records with their latest compiled prices.
      </div>
      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <div className="card">
          <h3 className="font-bold">🎯 Your preferences</h3>
          <div className="mt-3 grid gap-3.5 sm:grid-cols-2">
            {[["min_budget","Minimum budget (₹)"],["max_budget","Maximum budget (₹)"],["min_ram","Min RAM (GB)"],
              ["min_storage","Min storage (GB)"],["min_battery","Min battery (mAh)"]].map(([k, label]) => (
              <div key={k}><label className="field-label">{label}</label>
                <input className="input" type="number" value={prefs[k] ?? ""} onChange={set(k)} /></div>))}
            <div><label className="field-label">Preferred display type</label>
              <select className="input" onChange={(e) => setPrefs({ ...prefs, display_type: e.target.value })}>
                <option value="">Any</option>{["AMOLED", "OLED", "IPS LCD"].map((d) => <option key={d}>{d}</option>)}</select></div>
            <div><label className="field-label">Preferred processor tier</label>
              <select className="input" onChange={(e) => setPrefs({ ...prefs, preferred_processor_tier: e.target.value || null })}>
                <option value="">Any</option>{[4, 5, 6, 7, 8].map((t) => <option key={t} value={t}>Tier {t}+</option>)}</select></div>
            <label className="switch mt-2"><input type="checkbox" checked={!!prefs.prefer_5g} onChange={(e) => setPrefs({ ...prefs, prefer_5g: e.target.checked })} />
              <span className="text-xs text-ink-muted">prioritise 5G phones</span></label>
          </div>
          <button className="btn-grad mt-4" disabled={busy} onClick={run}>{busy ? "Scoring catalogue…" : "🎯 Find my top 5"}</button>
        </div>
        <div className="card">
          <h3 className="font-bold">🏷️ Best-of categories</h3>
          <p className="mb-2 text-xs text-ink-muted">leader of each theme, from the real catalogue</p>
          {categories.data && Object.entries(categories.data).map(([k, v]) => v && (
            <div key={k} className="flex justify-between border-b border-white/10 py-1.5 text-xs">
              <span>{v.title}</span>
              <span className="text-ink-muted">{v.brand} {v.model_name} · <b className="text-accent-cyan">{v.price != null && "₹" + Math.round(v.price).toLocaleString("en-IN")}</b></span>
            </div>))}
        </div>
      </div>
      {result && (
        <div className="space-y-3.5">
          {result.message && <div className="rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-[13px] text-amber-200">{result.message}</div>}
          {result.recommendations.map((r, i) => (
            <div key={r.variant_id} className="card">
              <div className="flex flex-wrap items-center gap-3">
                <DeviceArt brand={r.brand} variantId={r.variant_id} h={92} />
                <span className="badge bg-accent/20 text-violet-200">#{i + 1}</span>
                <b>{r.brand} {r.model_name}</b>
                <span className="badge bg-emerald-400/15 text-emerald-300">match {r.match_percentage}%</span>
                <span className="text-lg font-extrabold text-transparent bg-clip-text bg-grad">{r.price != null && "₹" + Math.round(r.price).toLocaleString("en-IN")}</span>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5 text-[11px] text-ink-muted">
                {[`${r.specs.processor_name} · tier ${r.specs.processor_tier}`, `${r.specs.ram_gb}/${r.specs.storage_gb}GB`,
                  `${r.specs.battery_mah}mAh`, `${r.specs.charging_watts}W`, `${r.specs.display_type} ${r.specs.refresh_rate_hz}Hz`,
                  `${r.specs.primary_camera_mp}MP`, r.specs.network_type].map((s, j) => (
                  <span key={j} className="rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5">{s}</span>))}
              </div>
              <p className="mt-2 text-xs text-ink-muted"><b>Why recommended:</b> {r.why_recommended.join(" · ")}.</p>
            </div>))}
          <p className="text-[11px] text-ink-dim">{result.note}</p>
        </div>
      )}
    </div>
  );
}
