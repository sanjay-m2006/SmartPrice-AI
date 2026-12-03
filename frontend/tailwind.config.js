/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        base: { 900: "#0b1024", 800: "#0e1330", 700: "#131a3a", 600: "#171f45" },
        ink: { DEFAULT: "#e4e9ff", muted: "#9aa5d1", dim: "#6b77a8" },
        accent: { DEFAULT: "#8b5cf6", blue: "#3b82f6", cyan: "#22d3ee" },
      },
      backgroundImage: {
        grad: "linear-gradient(135deg,#8b5cf6 0%,#3b82f6 100%)",
        "grad-soft": "linear-gradient(120deg,rgba(124,58,237,.28),rgba(37,99,235,.22) 55%,rgba(14,165,233,.16))",
      },
      borderRadius: { xl2: "1rem" },
    },
  },
  plugins: [],
};
