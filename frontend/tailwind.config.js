/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#96A78D",
          light: "#B6CEB4",
          softer: "#D9E9CF",
        },
        surface: {
          DEFAULT: "#F0F0F0",
          dark: "#E2E8DD",
        },
        ink: {
          DEFAULT: "#2F3C2C",
          soft: "#4B5C48",
        },
        accent: {
          DEFAULT: "#709B88",
          subtle: "#8FB9A2",
        },
      },
      boxShadow: {
        soft: "0 10px 30px rgba(47, 60, 44, 0.08)",
        card: "0 18px 40px rgba(111, 137, 106, 0.15)",
      },
      borderRadius: {
        xl: "1rem",
      },
      fontFamily: {
        sans: ["'Poppins'", "'Inter'", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
