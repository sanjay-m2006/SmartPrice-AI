import { Link } from "react-router-dom";
import DeviceArt from "./DeviceArt.jsx";
import { fmtINR } from "../utils/format.js";

export default function PhoneCard({ phone, compareAdd }) {
  return (
    <div className="phone-card card !p-0 flex flex-col overflow-hidden hover:-translate-y-1 hover:border-accent/50 transition">
      <div className="grid h-[124px] place-items-center bg-white/5">
        <DeviceArt brand={phone.brand} variantId={phone.variant_id} />
      </div>
      <div className="flex flex-1 flex-col gap-1.5 p-3.5">
        <div className="text-[10px] uppercase tracking-widest text-ink-dim font-bold">{phone.brand}</div>
        <div className="text-[14.5px] font-bold leading-tight">{phone.model_name}</div>
        <div className="flex flex-wrap gap-1">
          {[`${phone.ram_gb}GB RAM`, `${phone.storage_gb}GB`, phone.processor_name?.slice(0, 18),
            `${phone.battery_mah}mAh`, phone.display_type, phone.network_type === "5G" ? "5G" : null]
            .filter(Boolean).map((s, i) => (
              <span key={i} className="rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10.5px] text-ink-muted">{s}</span>
            ))}
        </div>
        <div className="mt-auto flex items-baseline gap-2 pt-2">
          {phone.price != null
            ? <span className="text-lg font-extrabold text-transparent bg-clip-text bg-grad">{fmtINR(phone.price)}</span>
            : <span className="text-sm text-ink-dim">Price unavailable</span>}
          <span className="text-[10.5px] text-ink-dim">{phone.retailer || ""}</span>
        </div>
        <div className="mt-2 flex gap-1.5">
          <Link to={`/phones/${phone.phone_id}`} className="btn-ghost !px-3 !py-1.5 !text-xs">View details</Link>
          {compareAdd && <button onClick={() => compareAdd(phone.variant_id)} className="btn-ghost !px-3 !py-1.5 !text-xs">Compare</button>}
        </div>
      </div>
    </div>
  );
}
