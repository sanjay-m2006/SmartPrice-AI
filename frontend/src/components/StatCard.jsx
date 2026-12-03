export default function StatCard({ label, value, hint, tone = "" }) {
  return (
    <div className="card relative overflow-hidden">
      <div className={`absolute left-0 top-0 h-[3px] w-full ${tone || "bg-grad"}`} />
      <div className="text-[11px] uppercase tracking-wider text-ink-muted">{label}</div>
      <div className="mt-1 text-2xl font-extrabold">{value}</div>
      <div className="text-[11px] text-ink-dim">{hint}</div>
    </div>
  );
}
