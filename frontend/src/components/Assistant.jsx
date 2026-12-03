import { useRef, useState } from "react";
import { Bot } from "lucide-react";
import { askAssistant } from "../services/api.js";

/** Floating AI assistant — talks to the backend NLU engine (same intent
    catalogue as the offline demo). Bot answers support markdown-lite:
    **bold**, `code` and bullet lines. A stable per-tab session id keeps
    follow-up memory ("more", "compare it with ...") working. */
const md = (s) =>
  String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/`([^`]+)`/g, '<code class="rounded bg-accent/20 px-1 py-0.5 text-[12px]">$1</code>');

const SUGGESTIONS = ["Compare iPhone 16 and Galaxy S24", "Best gaming phone under 30000",
  "Which category is Redmi Note 13?", "What is SHAP?"];

export default function Assistant() {
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState([{ who: "bot",
    text: "Hi! I'm the **SmartPrice AI assistant** — a local NLU engine wired to the real trained model and the full catalogue. I can compare phones, shortlist by budget and use-case, run actual predictions, explain specs and ML concepts, and handle everyday math. Ask anything!" }]);
  const [input, setInput] = useState("");
  const [chips, setChips] = useState(SUGGESTIONS);
  const [busy, setBusy] = useState(false);
  const bodyRef = useRef(null);
  const sessionId = useRef(Math.random().toString(36).slice(2) + Date.now().toString(36));

  const send = async (raw) => {
    const q = (raw ?? input).trim();
    if (!q || busy) return;
    setMsgs((m) => [...m, { who: "user", text: q }]);
    setInput("");
    setBusy(true);
    try {
      const { data } = await askAssistant(q, sessionId.current);
      setMsgs((m) => [...m, { who: "bot", text: data.answer }]);
      if (data.suggestions?.length) setChips(data.suggestions.slice(0, 4));
    } catch {
      setMsgs((m) => [...m, { who: "bot", text: "The assistant backend is unreachable — is the Flask API running on :5000?" }]);
    } finally {
      setBusy(false);
    }
    requestAnimationFrame(() => bodyRef.current?.scrollTo(0, bodyRef.current.scrollHeight));
  };

  return (
    <>
      {open && (
        <div className="fixed bottom-24 right-5 z-[95] flex h-[460px] w-[min(380px,calc(100vw-40px))] flex-col overflow-hidden rounded-2xl border border-white/20 bg-base-800 shadow-2xl">
          <div className="flex items-center gap-2 bg-grad px-4 py-3 text-sm font-bold">
            <Bot size={17} /> AI Mobile Assistant
            <span className="ml-auto text-[11px] font-normal">local NLU engine · live model · project data</span>
          </div>
          <div ref={bodyRef} className="flex flex-1 flex-col gap-2.5 overflow-y-auto p-3.5">
            {msgs.map((m, i) => (
              <div key={i} className={`max-w-[88%] whitespace-pre-line rounded-2xl px-3 py-2 text-[13.5px] leading-relaxed
                ${m.who === "bot" ? "self-start rounded-bl-sm bg-white/10 border border-white/10" : "self-end rounded-br-sm bg-grad"}`}
                dangerouslySetInnerHTML={m.who === "bot" ? { __html: md(m.text) } : undefined}>
                {m.who === "user" ? m.text : null}
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5 px-3 pb-1.5">
            {chips.map((s) => (
              <button key={s} onClick={() => send(s)} disabled={busy}
                className="rounded-full border border-accent/40 bg-accent/10 px-2.5 py-1 text-[11px] text-violet-200 hover:bg-accent/20">
                {s}</button>))}
          </div>
          <div className="flex gap-2 border-t border-white/10 p-3">
            <input className="input flex-1" value={input} placeholder="Ask anything — phones, budgets, math, ML…"
              onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} />
            <button className="btn-grad !px-3 !py-2 !text-xs" disabled={busy} onClick={() => send()}>{busy ? "…" : "Send"}</button>
          </div>
        </div>
      )}
      <button onClick={() => setOpen(!open)}
        className="fixed bottom-6 right-6 z-[95] grid h-14 w-14 place-items-center rounded-full bg-grad text-white shadow-xl shadow-indigo-500/50">
        <Bot size={26} />
      </button>
    </>
  );
}
