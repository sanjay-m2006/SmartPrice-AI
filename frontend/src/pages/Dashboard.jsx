import { Link } from "react-router-dom";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Zap, Smartphone, Scale, Sparkles } from "lucide-react";
import useApi from "../hooks/useApi.js";
import { getDashboard } from "../services/api.js";
import StatCard from "../components/StatCard.jsx";
import PhoneCard from "../components/PhoneCard.jsx";
import { CLASS_LABELS } from "../utils/format.js";

export default function Dashboard() {
  const { data, loading, error } = useApi(getDashboard, []);

  if (loading) return <p className="text-ink-muted">Loading dashboard from the Flask API…</p>;
  if (error) return <div className="card text-red-300">Backend unreachable — start it with <code>cd backend && python3 app.py</code>. ({error.message})</div>;
  const { stats, latest_phones: latest, brands } = data;

  const brandData = brands.slice(0, 10).map((b) => ({ name: b.brand_name, count: b.phone_count }));

  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-white/15 bg-grad-soft p-6 sm:p-7">
        <h1 className="text-2xl font-extrabold sm:text-3xl">
          Welcome to <span className="text-transparent bg-clip-text bg-grad">SmartPrice AI</span>
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-ink-muted">
          AI-powered smartphone price prediction and intelligent recommendation for the Indian market.
          All statistics below are loaded live from the Flask + MySQL backend.
        </p>
        <div className="mt-4 flex flex-wrap gap-2.5">
          <Link to="/predictor" className="btn-grad"><Zap size={16} /> Predict a price category</Link>
          <Link to="/explore" className="btn-ghost"><Smartphone size={16} /> Explore catalogue</Link>
          <Link to="/recommendations" className="btn-ghost"><Sparkles size={16} /> Get recommendations</Link>
          <Link to="/compare" className="btn-ghost"><Scale size={16} /> Compare phones</Link>
        </div>
      </section>

      <div className="grid grid-cols-2 gap-3.5 md:grid-cols-5">
        <StatCard label="Total smartphones" value={stats.total_variants} hint="variants in catalogue" />
        <StatCard label="Brands" value={stats.total_brands} hint="across all segments" tone="bg-gradient-to-r from-indigo-500 to-sky-500" />
        <StatCard label="Retailer listings" value={stats.total_listings} hint="tracked in database" tone="bg-gradient-to-r from-pink-500 to-violet-500" />
        <StatCard label="Predictions performed" value={stats.predictions_performed} hint="stored in prediction_history" tone="bg-gradient-to-r from-amber-400 to-pink-500" />
        <StatCard label="Last data sync" value={(stats.last_sync?.synced_at || "—").slice(0, 10)} hint={stats.last_sync?.provider || ""} />
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <div className="card">
          <h3 className="mb-1 font-bold">📱 Latest smartphones</h3>
          <p className="mb-3 text-xs text-ink-muted">Real records with their latest compiled price</p>
          <div className="grid gap-3.5 sm:grid-cols-2 xl:grid-cols-3">
            {latest.slice(0, 6).map((p) => <PhoneCard key={p.variant_id} phone={p} />)}
          </div>
        </div>
        <div className="space-y-4">
          <div className="card">
            <h3 className="mb-3 font-bold">🏷️ Popular brands</h3>
            <div className="flex flex-wrap gap-2">
              {brands.slice(0, 12).map((b) => (
                <Link key={b.brand_id} to={`/explore?brand=${encodeURIComponent(b.brand_name)}`}
                  className="badge bg-accent/15 text-violet-300">{b.brand_name} · {b.phone_count}</Link>
              ))}
            </div>
          </div>
          <div className="card">
            <h3 className="mb-3 font-bold">⚡ Quick actions</h3>
            <div className="flex flex-wrap gap-2">
              <Link to="/predictor" className="btn-ghost !py-1.5 !text-xs">Predict price</Link>
              <Link to="/explore" className="btn-ghost !py-1.5 !text-xs">Explore phones</Link>
              <Link to="/compare" className="btn-ghost !py-1.5 !text-xs">Compare</Link>
              <Link to="/recommendations" className="btn-ghost !py-1.5 !text-xs">Recommend</Link>
            </div>
          </div>
        </div>
      </div>

      <h3 className="pt-2 font-bold">📊 Brand-wise catalogue distribution</h3>
      <div className="card">
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={brandData}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,255,.15)" />
            <XAxis dataKey="name" tick={{ fill: "#9aa5d1", fontSize: 11 }} />
            <YAxis tick={{ fill: "#9aa5d1", fontSize: 11 }} allowDecimals={false} />
            <Tooltip contentStyle={{ background: "#131a3a", border: "1px solid rgba(148,163,255,.25)" }} />
            <Bar dataKey="count" fill="#8b5cf6" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="pt-2 text-[11px] leading-relaxed text-ink-dim">
        ML predictions are estimates of a price category, never actual selling prices. Catalogue
        prices are compiled from public retail listings and labelled with their source.
      </p>
    </div>
  );
}
