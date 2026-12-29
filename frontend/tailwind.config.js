/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // --- Radar palette -------------------------------------
        canvas: "#F3F6F8", // cool slate base
        chrome: {
          DEFAULT: "#122029", // deep slate — sidebar / dark chrome
          soft: "#1D2F3A",
          line: "#2A3F4B",
        },
        signal: {
          DEFAULT: "#0F766E", // teal — primary action
          soft: "#5EC4BA",
          deep: "#0B5A54",
        },
        moss: {
          DEFAULT: "#2B6A9B", // secondary blue
          soft: "#5B93BE",
        },
        haze: {
          // Muted text; dark enough for body copy (WCAG AA) on canvas and card.
          DEFAULT: "#5A6872",
          soft: "#84929C", // decorative only — not for text
        },
        card: "#FFFFFF",
        line: "#DAE2E7", // hairline borders

        // --- Shared aliases -------------------
        brand: {
          DEFAULT: "#2B6A9B",
          light: "#5B93BE",
          softer: "#E6EDF1",
        },
        surface: {
          DEFAULT: "#F3F6F8",
          dark: "#E9EFF2",
        },
        ink: {
          DEFAULT: "#14212A",
          soft: "#4A5963",
        },
        accent: {
          DEFAULT: "#0F766E",
          subtle: "#5EC4BA",
        },
      },
      boxShadow: {
        soft: "0 1px 2px rgba(20,33,42,0.04), 0 4px 12px rgba(20,33,42,0.05)",
        card: "0 1px 3px rgba(20,33,42,0.05), 0 14px 34px rgba(20,33,42,0.08)",
        signal: "0 6px 20px rgba(15,118,110,0.28)",
        chrome: "0 20px 45px rgba(18,32,41,0.30)",
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
      },
      fontFamily: {
        display: ["'Segoe UI Variable Display'", "'Inter'", "system-ui", "sans-serif"],
        sans: ["'Inter'", "system-ui", "-apple-system", "sans-serif"],
        mono: ["'Cascadia Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      letterSpacing: {
        widest: "0.18em",
      },
      keyframes: {
        "rise-in": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "meter-grow": {
          "0%": { transform: "scaleY(0.2)", opacity: "0.3" },
          "100%": { transform: "scaleY(1)", opacity: "1" },
        },
      },
      animation: {
        "rise-in": "rise-in 0.5s cubic-bezier(0.22, 1, 0.36, 1) both",
        "meter-grow": "meter-grow 0.5s cubic-bezier(0.22, 1, 0.36, 1) both",
      },
    },
  },
  plugins: [],
};
