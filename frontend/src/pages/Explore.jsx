import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { getPhones, getPhone, getPriceHistory } from "../services/api.js";
import PhoneCard from "../components/PhoneCard.jsx";
import { fmtINR } from "../utils/format.js";

export default function Explore() {
  const [params] = useSearchParams();
  const [filters, setFilters] = useState({ q: params.get("brand") || "", brand: params.get("brand") || "",
    max_price: "", min_ram: "", min_battery: "", display_type: "", network_type: "", sort: "latest" });
  const [data, setData] = useState(null);
  const [page, setPage] = useState(1);
  const [detail, setDetail] = useState(null);
  const [history, setHistory] = useState(null);

  const load = (p = 1) => {
    const clean = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== ""));
    getPhones({ ...clean, page: p, per_page: 12 }).then((r) => setData(r.data));
  };
  useEffect(() => { load(1); setPage(1); }, [filters]); // eslint-disable-line

  const open = async (phoneId) => {
    const { data: d } = await getPhone(phoneId);
    setDetail(d);
    const v = d.variants[0];
    if (v) { const { data: h } = await getPriceHistory(v.variant_id); setHistory(h); }
  };

  const F = () => (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <div><label className="field-label">Search</label>
        <input className="input" placeholder="model / brand / processor" value={filters.q}
          onChange={(e) => setFilters({ ...filters, q: e.target.value })} /></div>
      <div><label className="field-label">Brand</label>
        <input className="input" placeholder="e.g. Samsung" value={filters.brand}
          onChange={(e) => setFilters({ ...filters, brand: e.target.value })} /></div>
      <div><label className="field-label">Max budget (₹)</label>
        <input className="input" type="number" value={filters.max_price}
          onChange={(e) => setFilters({ ...filters, max_price: e.target.value })} /></div>
      <div><label className="field-label">Min RAM (GB)</label>
        <select className="input" value={filters.min_ram} onChange={(e) => setFilters({ ...filters, min_ram: e.target.value })}>
          <option value="">Any</option>{[4, 6, 8, 12, 16].map((v) => <option key={v}>{v}</option>)}</select></div>
      <div><label className="field-label">Min battery (mAh)</label>
        <input className="input" type="number" value={filters.min_battery}
          onChange={(e) => setFilters({ ...filters, min_battery: e.target.value })} /></div>
      <div><label className="field-label">Display type</label>
        <select className="input" value={filters.display_type} onChange={(e) => setFilters({ ...filters, display_type: e.target.value })}>
          <option value="">Any</option>{["AMOLED", "OLED", "IPS LCD"].map((v) => <option key={v}>{v}</option>)}</select></div>
      <div><label className="field-label">Network</label>
        <select className="input" value={filters.network_type} onChange={(e) => setFilters({ ...filters, network_type: e.target.value })}>
          <option value="">Any</option>{["5G", "4G"].map((v) => <option key={v}>{v}</option>)}</select></div>
      <div><label className="field-label">Sort by</label>
        <select className="input" value={filters.sort} onChange={(e) => setFilters({ ...filters, sort: e.target.value })}>
          <option value="latest">Latest discovered</option><option value="price_asc">Price: low → high</option>
          <option value="price_desc">Price: high → low</option><option value="ram">RAM</option>
          <option value="battery">Battery</option></select></div>
    </div>
  );

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3 text-[13px] text-amber-200">
        <b>Data source:</b> real phone records with prices compiled from public retail listings.
        Prices marked <span className="badge bg-amber-400/20 text-amber-200">demo</span> are labelled simulated
        observations; live retailer prices arrive via the API.SH integration once a key is configured.
      </div>
      <div className="card"><F />
        <div className="mt-3 flex items-center gap-3 text-xs text-ink-muted">
          {data && <span>{data.total} results · page {data.page}/{data.total_pages}</span>}
        </div>
      </div>
      <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {data?.items.map((p) => (
          <div key={p.variant_id}>
            <PhoneCard phone={p} />
            <button className="btn-ghost mt-2 w-full !py-1.5 !text-xs" onClick={() => open(p.phone_id)}>
              Price history & full specs</button>
          </div>
        ))}
        {data && data.items.length === 0 && <div className="empty col-span-full">No phones match these filters.</div>}
      </div>
      {data && page < data.total_pages && (
        <button className="btn-ghost mx-auto block" onClick={() => { const n = page + 1; setPage(n); load(n); }}>Load more</button>
      )}

      {detail && (
        <div className="fixed inset-0 z-[100] flex items-start justify-center overflow-y-auto bg-black/70 p-4 backdrop-blur"
          onClick={(e) => e.target === e.currentTarget && setDetail(null)}>
          <div className="w-full max-w-4xl rounded-3xl border border-white/20 bg-base-800 p-6">
            <div className="mb-3 flex items-start justify-between">
              <div>
                <div className="text-xs uppercase tracking-widest text-ink-dim font-bold">{detail.brand_name}</div>
                <h3 className="text-xl font-extrabold">{detail.model_name}</h3>
              </div>
              <button className="btn-ghost !px-3 !py-1.5 !text-xs" onClick={() => setDetail(null)}>Close ✕</button>
            </div>
            <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
              <div className="space-y-4">
                {history && history.history.length > 0 && (
                  <div className="card">
                    <h4 className="font-bold">📈 Price history — {detail.variants[0]?.variant_name}</h4>
                    <p className="mb-2 text-xs text-ink-muted">
                      current {fmtINR(history.stats.current_price)} · lowest {fmtINR(history.stats.lowest_recorded)} ·
                      highest {fmtINR(history.stats.highest_recorded)}
                    </p>
                    <ResponsiveContainer width="100%" height={170}>
                      <LineChart data={history.history.map((h) => ({ date: (h.recorded_at || "").slice(0, 10), price: h.price }))}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
                        <XAxis dataKey="date" tick={{ fill: "#9aa5d1", fontSize: 10 }} />
                        <YAxis domain={["auto", "auto"]} tick={{ fill: "#9aa5d1", fontSize: 10 }} />
                        <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
                        <Line type="monotone" dataKey="price" stroke="#3b82f6" strokeWidth={2.5} dot={{ fill: "#22d3ee" }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
                <div className="card overflow-x-auto">
                  <h4 className="mb-2 font-bold">🛒 Variants & prices</h4>
                  <table className="w-full text-sm">
                    <thead><tr className="text-left text-[11px] uppercase tracking-wider text-ink-muted">
                      <th className="py-2">Variant</th><th>Latest price</th><th>Retailer</th></tr></thead>
                    <tbody>{detail.variants.map((v) => (
                      <tr key={v.variant_id} className="border-t border-white/10">
                        <td className="py-2">{v.ram_gb}GB / {v.storage_gb}GB</td>
                        <td>{v.price_available ? fmtINR(v.price) : "unavailable"}</td>
                        <td className="text-ink-muted">{v.retailer || "—"}</td></tr>))}
                    </tbody></table>
                </div>
              </div>
              <div className="card overflow-x-auto">
                <h4 className="mb-2 font-bold">🔧 Full specifications</h4>
                <table className="w-full text-sm">
                  <tbody>
                    {[["Processor", detail.processor_name], ["Performance tier", `${detail.processor_tier}/8`],
                      ["Battery", `${detail.battery_mah}mAh`], ["Charging", `${detail.charging_watts}W`],
                      ["Display", detail.display_type], ["Refresh rate", `${detail.refresh_rate_hz}Hz`],
                      ["Brightness", `${detail.brightness_nits} nits`], ["Primary camera", `${detail.primary_camera_mp}MP`],
                      ["Selfie camera", `${detail.selfie_camera_mp}MP`], ["Network", detail.network_type],
                      ["Dual SIM", detail.dual_sim ? "Yes" : "No"], ["Source", detail.source_name]].map(([k, v]) => (
                      <tr key={k} className="border-t border-white/10"><td className="py-2 text-ink-muted">{k}</td><td className="py-2">{v}</td></tr>))}
                  </tbody></table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
