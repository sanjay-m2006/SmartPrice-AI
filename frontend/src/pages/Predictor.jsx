import { useState } from "react";
import { predictPrice, getPredictions } from "../services/api.js";
import { CLASS_LABELS, fmtINR } from "../utils/format.js";
import { SPEC_OPTIONS } from "../utils/specOptions.jsx";

const DEFAULTS = { ram_gb: 8, storage_gb: 128, battery_mah: 5000, primary_camera_mp: 50,
  selfie_camera_mp: 16, processor_tier: 4, display_type: "AMOLED", network_type: "5G",
  dual_sim: "Yes", brightness_nits: 1200, charging_watts: 33, refresh_rate_hz: 120 };

const BAND = (c) => c === 5 ? "₹80,000 and above" : `${fmtINR([0,0,10000,20000,35000,50000][c])} – ${fmtINR([9999,19999,34999,49999,79999][c])}`;

export default function Predictor() {
  const [form, setForm] = useState(DEFAULTS);
  const [result, setResult] = useState(null);
  const [errors, setErrors] = useState([]);
  const [savedMsg, setSavedMsg] = useState("");
  const [busy, setBusy] = useState(false);
  // dropdown values arrive as strings — convert the numeric specification keys back
  const NUMERIC_KEYS = new Set(["ram_gb", "storage_gb", "battery_mah", "primary_camera_mp",
    "selfie_camera_mp", "processor_tier", "brightness_nits", "charging_watts", "refresh_rate_hz"]);
  const set = (k) => (e) => setForm({ ...form, [k]: NUMERIC_KEYS.has(k) ? +e.target.value : e.target.value });

  const submit = async (save) => {
    setBusy(true); setErrors([]); setSavedMsg("");
    try {
      const { data } = await predictPrice({ ...form, save });
      setResult(data);
      if (data.prediction_id) setSavedMsg(`✓ Prediction saved to Prediction History (record #${data.prediction_id})`);
    } catch (err) {
      setErrors(err.response?.data?.details || [err.message]);
      setResult(null);
    } finally { setBusy(false); }
  };

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-sky-400/40 bg-sky-400/10 px-4 py-3 text-[13px] text-sky-200">
        The predictor outputs a machine-learning <b>price category</b> with probabilities and SHAP
        reasoning — <b>not</b> an actual selling price. Real prices live in Explore Smartphones.
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <div className="card">
          <h3 className="font-bold">🧠 Essential specifications</h3>
          <p className="mb-3 text-xs text-ink-muted">Values are validated server-side (reasonable ranges, required fields)</p>
          <div className="grid gap-3.5 sm:grid-cols-2">
            <div><label className="field-label">RAM <b className="text-red-400">*</b></label>
              <select className="input" value={form.ram_gb} onChange={set("ram_gb")}>
                {SPEC_OPTIONS.RAM_GB.map((v) => <option key={v} value={v}>{v} GB</option>)}</select></div>
            <div><label className="field-label">Storage (GB) <b className="text-red-400">*</b></label>
              <select className="input" value={form.storage_gb} onChange={set("storage_gb")}>
                {[32, 64, 128, 256, 512, 1024].map((v) => <option key={v}>{v}</option>)}</select></div>
            <div><label className="field-label">Battery capacity <b className="text-red-400">*</b></label>
              <select className="input" value={form.battery_mah} onChange={set("battery_mah")}>
                {SPEC_OPTIONS.BATTERY_MAH.map((v) => <option key={v} value={v}>{v.toLocaleString("en-IN")} mAh</option>)}</select></div>
            <div><label className="field-label">Primary camera</label>
              <select className="input" value={form.primary_camera_mp} onChange={set("primary_camera_mp")}>
                {SPEC_OPTIONS.PRIMARY_CAMERA_MP.map((v) => <option key={v} value={v}>{v} MP</option>)}</select></div>
            <div><label className="field-label">Selfie camera</label>
              <select className="input" value={form.selfie_camera_mp} onChange={set("selfie_camera_mp")}>
                {SPEC_OPTIONS.SELFIE_CAMERA_MP.map((v) => <option key={v} value={v}>{v} MP</option>)}</select></div>
            <div><label className="field-label">Processor tier (1–8) <b className="text-red-400">*</b></label>
              <select className="input" value={form.processor_tier} onChange={set("processor_tier")}>
                {[1,2,3,4,5,6,7,8].map((t) => <option key={t} value={t}>Tier {t}</option>)}</select></div>
            <div><label className="field-label">Display type</label>
              <select className="input" value={form.display_type} onChange={set("display_type")}>
                {["AMOLED", "OLED", "IPS LCD"].map((d) => <option key={d}>{d}</option>)}</select></div>
            <div><label className="field-label">Network</label>
              <select className="input" value={form.network_type} onChange={set("network_type")}>
                {["3G", "4G", "5G"].map((n) => <option key={n}>{n}</option>)}</select></div>
            <div><label className="field-label">Dual SIM</label>
              <select className="input" value={form.dual_sim} onChange={set("dual_sim")}>
                <option>Yes</option><option>No</option></select></div>
            <div><label className="field-label">Peak brightness</label>
              <select className="input" value={form.brightness_nits} onChange={set("brightness_nits")}>
                {SPEC_OPTIONS.BRIGHTNESS_NITS.map((v) => <option key={v} value={v}>{v.toLocaleString("en-IN")} nits</option>)}</select></div>
            <div><label className="field-label">Charging speed</label>
              <select className="input" value={form.charging_watts} onChange={set("charging_watts")}>
                {SPEC_OPTIONS.CHARGING_WATTS.map((v) => <option key={v} value={v}>{v} W</option>)}</select></div>
            <div><label className="field-label">Refresh rate (Hz)</label>
              <select className="input" value={form.refresh_rate_hz} onChange={set("refresh_rate_hz")}>
                {[60, 90, 120, 144, 165].map((r) => <option key={r}>{r}</option>)}</select></div>
          </div>
          {errors.length > 0 && (
            <div className="mt-3 rounded-xl border border-red-400/40 bg-red-400/10 px-3.5 py-2.5 text-[13px] text-red-300">
              <b>Validation failed:</b><br />{errors.map((e, i) => <span key={i}>{e}<br /></span>)}
            </div>
          )}
          {savedMsg && (
            <div className="mt-3 rounded-xl border border-emerald-400/40 bg-emerald-400/10 px-3.5 py-2.5 text-[13px] font-semibold text-emerald-300">
              {savedMsg}
            </div>
          )}
          <div className="mt-4 flex flex-wrap gap-2.5">
            <button className="btn-grad" disabled={busy} onClick={() => submit(false)}>⚡ {busy ? "Predicting…" : "Predict price category"}</button>
            <button className="btn-ghost" disabled={busy} onClick={() => submit(true)}>💾 Predict & save to history</button>
            <button className="btn-ghost" onClick={() => { setForm(DEFAULTS); setResult(null); }}>Reset</button>
          </div>
        </div>

        <div className="space-y-4">
          {result && (
            <>
              <div className="card">
                <h3 className="font-bold">🎯 Prediction result</h3>
                <div className="mt-2 text-[13px] text-ink-muted">Predicted price category</div>
                <div className="text-[26px] font-extrabold text-transparent bg-clip-text bg-grad">{result.predicted_category}</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  <span className="badge bg-accent/20 text-violet-200">model: {result.model_name}</span>
                  <span className="badge bg-emerald-400/15 text-emerald-300">class {result.predicted_class}</span>
                </div>
                <p className="mt-3 text-xs text-ink-muted">ML estimate of a price <b>category</b> — range {BAND(result.predicted_class)}. Not a selling price.</p>
                <p className="mt-2 text-xs leading-relaxed">💡 {result.explanation_text}</p>
              </div>
              <div className="card">
                <h3 className="font-bold">📈 Probability distribution</h3>
                <div className="mt-2 space-y-2">
                  {Object.entries(result.probabilities).map(([label, p]) => (
                    <div key={label} className="flex items-center gap-2 text-xs">
                      <div className="w-36 shrink-0 text-ink-muted">{label}</div>
                      <div className="h-2.5 flex-1 rounded-md bg-white/10">
                        <div className="h-full rounded-md bg-grad" style={{ width: `${Math.max(p * 100, 1.5)}%` }} />
                      </div>
                      <div className="w-12 text-right font-bold text-accent-cyan">{(p * 100).toFixed(1)}%</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="card">
                <h3 className="font-bold">💡 SHAP top contributors</h3>
                <div className="mt-2 space-y-2">
                  {result.top_contributors.map((c) => (
                    <div key={c.feature} className="flex items-center gap-2 text-xs">
                      <div className="w-40 shrink-0 truncate text-ink-muted">{c.feature}</div>
                      <div className="h-2.5 flex-1 rounded-md bg-white/10">
                        <div className={`h-full rounded-md ${c.direction === "toward" ? "bg-grad" : "bg-gradient-to-r from-amber-400 to-red-500"}`}
                          style={{ width: `${Math.min(Math.abs(c.contribution) * 12 + 3, 100)}%` }} />
                      </div>
                      <div className={`w-14 text-right font-bold ${c.direction === "toward" ? "text-emerald-400" : "text-amber-400"}`}>
                        {c.contribution > 0 ? "+" : ""}{c.contribution.toFixed(2)}</div>
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-[11px] text-ink-dim">Predicted at {new Date(result.timestamp).toLocaleString("en-IN")} · explanation generated from the trained model (never hardcoded)</p>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
