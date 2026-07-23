/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // --- Signal design system -------------------------------------
        canvas: "#FBFAF7", // warm paper base
        chrome: {
          DEFAULT: "#16201C", // deep forest — sidebar / dark chrome
          soft: "#22302A",
          line: "#2C3A33",
        },
        signal: {
          DEFAULT: "#EC5B29", // vermilion — primary action / hot / Tier A
          soft: "#F0764A",
          deep: "#C8461C",
        },
        moss: {
          DEFAULT: "#4C7A5B", // Tier B / secondary green
          soft: "#6E9A7C",
        },
        haze: {
          // Muted text. Same grey-green character, dark enough to read:
          // 4.80:1 on canvas and 5.01:1 on card, so it clears WCAG AA for
          // body text. The previous #8A9691 was 2.94:1 — below even the 3:1
          // large-text floor — and it's the default for every eyebrow, table
          // header, hint and empty state in the app.
          DEFAULT: "#66726D",
          soft: "#8A9691", // decorative only — not for text
        },
        card: "#FFFFFF",
        line: "#EAE5DC", // hairline borders on paper
        tier: {
          a: "#EC5B29",
          b: "#4C7A5B",
          c: "#B4BBB6",
        },

        // --- Legacy token names, remapped to Signal -------------------
        // Existing screens reference these; remapping shifts them all.
        brand: {
          DEFAULT: "#4C7A5B",
          light: "#6E9A7C",
          softer: "#EDEBE3",
        },
        surface: {
          DEFAULT: "#FBFAF7",
          dark: "#F1EDE4",
        },
        ink: {
          DEFAULT: "#17201B",
          soft: "#55605A",
        },
        accent: {
          DEFAULT: "#EC5B29",
          subtle: "#F0764A",
        },
      },
      boxShadow: {
        soft: "0 1px 2px rgba(23,32,27,0.04), 0 4px 12px rgba(23,32,27,0.05)",
        card: "0 1px 3px rgba(23,32,27,0.05), 0 14px 34px rgba(23,32,27,0.08)",
        signal: "0 6px 20px rgba(236,91,41,0.28)",
        chrome: "0 20px 45px rgba(22,32,28,0.30)",
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
      },
      fontFamily: {
        display: ["'Space Grotesk'", "'Inter'", "system-ui", "sans-serif"],
        sans: ["'Inter'", "system-ui", "-apple-system", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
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
