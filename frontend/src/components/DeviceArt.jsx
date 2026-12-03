/** Device art for phone cards: brand-style back-panel product render
    (public/phones/<brand>.webp) with the SVG placeholder as fallback. */
import { useState } from "react";

const COLORS = {
  Samsung: ["#6366f1", "#8b5cf6"], Apple: ["#94a3b8", "#64748b"], Redmi: ["#f59e0b", "#ef4444"],
  Poco: ["#facc15", "#f59e0b"], Realme: ["#facc15", "#f97316"], OnePlus: ["#ef4444", "#f87171"],
  Motorola: ["#22d3ee", "#3b82f6"], Vivo: ["#3b82f6", "#6366f1"], iQOO: ["#facc15", "#f59e0b"],
  Oppo: ["#22c55e", "#84cc16"], Nothing: ["#e2e8f0", "#94a3b8"], Google: ["#34d399", "#22d3ee"],
  Infinix: ["#34d399", "#10b981"], Xiaomi: ["#f97316", "#ef4444"], Honor: ["#60a5fa", "#3b82f6"],
  Asus: ["#a855f7", "#6366f1"],
};

export default function DeviceArt({ brand, variantId, h = 104 }) {
  const [c1, c2] = COLORS[brand] || ["#8b5cf6", "#3b82f6"];
  const gid = `g${variantId ?? brand ?? 0}`;
  const [broken, setBroken] = useState(false);
  if (!broken) {
    return (
      <div
        className="overflow-hidden rounded-xl border border-white/10 shadow-[0_6px_16px_rgba(0,0,0,.5)]"
        style={{ width: h * 0.62, height: h, background: "#0b1226" }}
      >
        <img
          src={`/phones/${encodeURIComponent(brand)}.webp`}
          alt={`${brand} phone back`}
          loading="lazy"
          draggable={false}
          className="h-full w-full object-cover"
          onError={() => setBroken(true)}
        />
      </div>
    );
  }
  return (
    <svg viewBox={`0 0 56 ${h}`} className="h-[110px] drop-shadow-lg">
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor={c1} /><stop offset="1" stopColor={c2} />
        </linearGradient>
      </defs>
      <rect x="13" y="2" width="30" height={h - 4} rx="6" fill={`url(#${gid})`} stroke="rgba(255,255,255,.35)" />
      <rect x="16" y="7" width="24" height={h - 16} rx="3.5" fill="rgba(5,8,25,.55)" />
      <circle cx="28" cy={h / 2} r="8.5" fill="rgba(255,255,255,.16)" />
      <text x="28" y={h / 2 + 3} fontSize="7" fill="#fff" textAnchor="middle" fontWeight="700">
        {(brand || "").slice(0, 6).toUpperCase()}
      </text>
    </svg>
  );
}
