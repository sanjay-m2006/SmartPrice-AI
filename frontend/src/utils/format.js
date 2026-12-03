export const fmtINR = (v) => (v == null ? "—" : "₹" + Math.round(v).toLocaleString("en-IN"));
export const CLASS_LABELS = [
  "Below ₹10,000", "₹10,000–₹19,999", "₹20,000–₹34,999",
  "₹35,000–₹49,999", "₹50,000–₹79,999", "₹80,000 and above",
];
export const CLASS_COLORS = ["#8b5cf6", "#6366f1", "#3b82f6", "#0ea5e9", "#06b6d4", "#f59e0b"];
