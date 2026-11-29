/** @type {import('tailwindcss').Config} */
// Lakshan Setu design tokens.
// Idea: the Indian OPD slip. Ballpoint/stamp ink blue, a marigold highlighter
// over the patient's own words, a red "urgent" stamp, on cool white paper.
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: "#16204A",
          muted: "#4A5578",
          faint: "#646E92",
        },
        stamp: {
          DEFAULT: "#2B3FA0",
          deep: "#1F2E7A",
          soft: "#E8EBF7",
        },
        // Logo blue: the one dark band, the "Doctor sees" bar, the browser theme colour.
        setu: "#04227C",
        canvas: "#F3F5FA",
        paper: "#FFFFFF",
        line: "#DDE2EE",
        marigold: {
          DEFAULT: "#F2A20C",
          soft: "#FFF3D6",
          deep: "#8A5A00",
        },
        alert: {
          DEFAULT: "#C42B1C",
          soft: "#FDECEA",
        },
        done: {
          DEFAULT: "#1F7A4A",
          soft: "#E5F3EB",
        },
        // Older names kept so existing components keep working.
        primary: { DEFAULT: "#2B3FA0", foreground: "#FFFFFF" },
        page: "#F3F5FA",
        danger: { DEFAULT: "#C42B1C", bg: "#FDECEA" },
        caution: { DEFAULT: "#C98500", bg: "#FFF3D6" },
        quote: "#F2A20C",
      },
      fontFamily: {
        sans: ["Mukta", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["'Tiro Devanagari Hindi'", "Georgia", "serif"],
        devanagari: ["Mukta", "sans-serif"],
      },
      boxShadow: {
        slip: "0 1px 0 #DDE2EE, 0 12px 32px -16px rgba(22, 32, 74, 0.25)",
        lift: "0 20px 48px -24px rgba(22, 32, 74, 0.45)",
      },
      keyframes: {
        marquee: {
          from: { transform: "translateX(0)" },
          to: { transform: "translateX(-50%)" },
        },
        "ring-out": {
          "0%": { transform: "scale(0.8)", opacity: "0.55" },
          "100%": { transform: "scale(1.9)", opacity: "0" },
        },
        "fade-in": {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        "soft-pulse": {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(31, 122, 74, 0.45)" },
          "50%": { boxShadow: "0 0 0 14px rgba(31, 122, 74, 0)" },
        },
      },
      animation: {
        marquee: "marquee 70s linear infinite",
        "ring-out": "ring-out 2.6s ease-out infinite",
        "soft-pulse": "soft-pulse 1.8s ease-in-out infinite",
        "fade-in": "fade-in 150ms ease-out",
      },
    },
  },
  plugins: [],
};
