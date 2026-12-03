import { useParams, Link } from "react-router-dom";
import useApi from "../hooks/useApi.js";
import { getPhone } from "../services/api.js";
import DeviceArt from "../components/DeviceArt.jsx";
import { fmtINR } from "../utils/format.js";

export default function PhoneDetails() {
  const { phoneId } = useParams();
  const { data: phone, loading, error } = useApi(() => getPhone(phoneId), [phoneId]);
  if (loading) return <p className="text-ink-muted">Loading phone…</p>;
  if (error || !phone) return <div className="card">Phone not found. <Link to="/explore" className="text-accent-cyan">Back to Explore</Link></div>;

  return (
    <div className="space-y-5">
      <Link to="/explore" className="text-sm text-accent-cyan">← Back to Explore</Link>
      <div className="card flex flex-wrap items-center gap-5">
        <div className="rounded-2xl bg-white/5 p-3"><DeviceArt brand={phone.brand_name} variantId={phone.phone_id} /></div>
        <div className="min-w-0 flex-1">
          <h2 className="text-2xl font-extrabold">{phone.brand_name} {phone.model_name}</h2>
          <p className="text-sm text-ink-muted">{phone.processor_name} · tier {phone.processor_tier}/8 ·
            {phone.display_type} {phone.refresh_rate_hz}Hz · {phone.battery_mah}mAh · {phone.charging_watts}W</p>
        </div>
      </div>
      <div className="card overflow-x-auto">
        <h3 className="mb-3 font-bold">🛒 Available variants, retailer prices & links</h3>
        <table className="w-full min-w-[560px] text-sm">
          <thead><tr className="text-left text-[11px] uppercase tracking-wider text-ink-muted">
            <th className="py-2">Variant</th><th>Latest price</th><th>MRP</th><th>Retailer</th>
            <th>Availability</th><th>Last checked</th><th></th></tr></thead>
          <tbody>{phone.variants.map((v) => (
            <tr key={v.variant_id} className="border-t border-white/10">
              <td className="py-2">{v.ram_gb}GB / {v.storage_gb}GB</td>
              <td>{v.price_available ? fmtINR(v.price) : "unavailable"}</td>
              <td>{v.mrp ? fmtINR(v.mrp) : "—"}</td>
              <td>{v.retailer || "—"}</td>
              <td><span className="badge bg-emerald-400/15 text-emerald-300">{v.availability || "unknown"}</span></td>
              <td className="text-ink-muted">{(v.last_checked || "").slice(0, 10) || "—"}</td>
              <td>{v.product_url ? <a className="text-accent-cyan" href={v.product_url} target="_blank" rel="noreferrer">Open</a> : "—"}</td>
            </tr>))}</tbody></table>
        <p className="mt-2 text-[11px] text-ink-dim">Prices shown are the latest verified observations in the
          database with their timestamps — they are labelled live only when the sync service recently checked them.</p>
      </div>
    </div>
  );
}
