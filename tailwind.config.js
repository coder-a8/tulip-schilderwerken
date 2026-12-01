/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./core/**/*.py",
    "./dashboard/**/*.py",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#FAFAF9",
        paper: "#FFFFFF",
        ink: "#0F172A",
        slateink: "#1E293B",
        muted: "#64748B",
        line: "#E7E5E4",
        tulip: {
          DEFAULT: "#EA580C",
          50: "#FFF7ED",
          100: "#FFEDD5",
          200: "#FED7AA",
          500: "#F97316",
          600: "#EA580C",
          700: "#C2410C",
          800: "#9A3412",
        },
        trust: {
          DEFAULT: "#15803D",
          50: "#F0FDF4",
          100: "#DCFCE7",
          700: "#15803D",
        },
        sand: "#F5F0E8",
      },
      fontFamily: {
        sans: ["InterVariable", "Inter", "ui-sans-serif", "system-ui", "Segoe UI", "sans-serif"],
        display: ["FrauncesVariable", "Fraunces", "Georgia", "Cambria", "serif"],
      },
      fontSize: {
        "display-xl": ["clamp(2.75rem, 6vw, 4.5rem)", { lineHeight: "1.02", letterSpacing: "-0.02em" }],
        "display-lg": ["clamp(2.25rem, 4.5vw, 3.5rem)", { lineHeight: "1.06", letterSpacing: "-0.02em" }],
        "display-md": ["clamp(1.875rem, 3vw, 2.5rem)", { lineHeight: "1.12", letterSpacing: "-0.015em" }],
      },
      borderRadius: {
        "4xl": "2rem",
      },
      boxShadow: {
        soft: "0 18px 45px -25px rgba(15, 23, 42, 0.25)",
        card: "0 1px 2px rgba(15, 23, 42, 0.04), 0 12px 32px -18px rgba(15, 23, 42, 0.18)",
        float: "0 30px 70px -30px rgba(15, 23, 42, 0.35)",
      },
      backgroundImage: {
        "hero-glow":
          "radial-gradient(60% 55% at 75% 20%, rgba(234, 88, 12, 0.10) 0%, rgba(250, 250, 249, 0) 70%), radial-gradient(45% 45% at 10% 85%, rgba(21, 128, 61, 0.08) 0%, rgba(250, 250, 249, 0) 70%)",
        "navy-fade": "linear-gradient(145deg, #0F172A 0%, #16233C 55%, #1E293B 100%)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.5s ease-out both",
      },
    },
  },
  plugins: [],
};
