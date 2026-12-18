/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        charcoal: "#080D14",
        navy: "#0D1722",
        panel: "#111D2B",
        "panel-raised": "#172638",
        line: "#22364C",
        ink: "#E8EFF7",
        muted: "#8CA1B7",
        accent: {
          DEFAULT: "#2563EB",
          soft: "#112A4A",
          bright: "#7DBBFF",
        },
        signal: {
          DEFAULT: "#21B8CC",
          soft: "#0B3039",
          bright: "#67E8F9",
        },
        amber: {
          DEFAULT: "#D89A3D",
          soft: "#3B2B16",
        },
        danger: {
          DEFAULT: "#D96B6B",
          soft: "#3D2025",
        },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Cascadia Code", "Consolas", "monospace"],
      },
      boxShadow: {
        panel: "0 1px 0 rgba(255,255,255,0.03) inset, 0 16px 40px rgba(0,0,0,0.24)",
      },
    },
  },
  plugins: [],
};