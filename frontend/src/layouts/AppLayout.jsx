import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { LayoutDashboard, Cpu, Smartphone, Scale, Sparkles,
         BarChart3, History, Settings, Menu, Smartphone as PhoneIcon } from "lucide-react";
import Assistant from "../components/Assistant.jsx";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/predictor", label: "AI Price Predictor", icon: Cpu },
  { to: "/explore", label: "Explore Smartphones", icon: Smartphone },
  { to: "/compare", label: "Compare", icon: Scale },
  { to: "/recommendations", label: "Smart Recommendations", icon: Sparkles },
  { to: "/insights", label: "ML Insights", icon: BarChart3 },
  { to: "/history", label: "Prediction History", icon: History },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function AppLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="flex min-h-screen">
      {/* persistent sidebar (desktop) / slide-over (mobile) */}
      <aside className={`fixed lg:sticky top-0 z-50 h-screen w-60 shrink-0 overflow-y-auto
          border-r border-white/10 bg-gradient-to-b from-[#0f1430] to-[#0b1024] p-4
          transition-transform lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex items-center gap-2.5 px-2 pb-5">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-grad shadow-lg shadow-indigo-500/40">
            <PhoneIcon size={22} className="text-white" />
          </div>
          <div>
            <div className="text-[17px] font-extrabold">Smart<span className="text-transparent bg-clip-text bg-grad">Price</span> AI</div>
            <div className="text-[10px] uppercase tracking-widest text-ink-dim">ML price intelligence</div>
          </div>
        </div>
        <nav className="space-y-1">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)}
              className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium
                ${isActive ? "bg-grad text-white shadow-lg shadow-indigo-500/30" : "text-ink-muted hover:bg-accent/10 hover:text-ink"}`}>
              <Icon size={17} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-8 px-2 text-[11px] leading-relaxed text-ink-dim">
          Full-stack build: React + Vite frontend, Flask API, MySQL, scikit-learn + SHAP.
        </div>
      </aside>
      {open && <div className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={() => setOpen(false)} />}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-40 flex items-center gap-3 border-b border-white/10 bg-base-900/70 px-5 py-3 backdrop-blur">
          <button className="rounded-lg border border-white/20 px-2.5 py-1 lg:hidden" onClick={() => setOpen(!open)}><Menu size={18} /></button>
          <div className="min-w-0">
            <div className="text-xs text-ink-dim">Home</div>
            <div className="truncate text-[17px] font-bold">SmartPrice AI</div>
          </div>
          <div className="ml-auto hidden items-center gap-2 sm:flex">
            <span className="badge border border-white/15 text-ink-muted">ML price categories · real catalogue</span>
          </div>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
          <Outlet />
        </main>
      </div>
      <Assistant />
    </div>
  );
}
