export default function Settings() {
  return (
    <div className="space-y-4">
      <div className="card">
        <h3 className="font-bold">📦 About</h3>
        <p className="mt-2 text-xs leading-relaxed text-ink-muted">
          SmartPrice AI — React (Vite + Tailwind + Recharts) frontend, Flask REST backend,
          MySQL database (SQLite dev fallback), scikit-learn pipeline (KNN / SVM / Random Forest /
          Decision Tree + Logistic Regression baseline) with SHAP explanations, APScheduler
          synchronisation against API.SH providers. ML predictions are price-category estimates,
          never actual selling prices.
        </p>
      </div>
    </div>
  );
}
