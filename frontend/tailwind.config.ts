import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#F6F5F1",
        surface: "#FCFCFA",
        ink: "#181A1B",
        "ink-soft": "#3F474A",
        muted: "#6F7876",
        line: "#E6E4DE",
        brand: {
          50: "#F2F7F5",
          100: "#E3EFEB",
          200: "#C7DDD5",
          400: "#6A9E8E",
          500: "#3D7F6D",
          600: "#1F5C4E",
          700: "#184A3F",
          900: "#16322C",
          950: "#121C1A",
        },
        copper: {
          50: "#FBF6F1",
          100: "#F3E8DA",
          400: "#D89B63",
          500: "#C47A2C",
          600: "#A85F1E",
        },
        success: {
          50: "#F2F8F4",
          600: "#2F7A57",
          700: "#246147",
        },
        danger: {
          50: "#FBF4F3",
          600: "#B6544A",
          700: "#94423A",
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "Plus Jakarta Sans", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "Instrument Serif", "Georgia", "serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      borderRadius: {
        "4xl": "2rem",
        "5xl": "2.5rem",
      },
      boxShadow: {
        soft: "0 1px 2px rgba(24,26,27,0.03), 0 10px 30px rgba(24,26,27,0.04)",
        float: "0 2px 8px rgba(24,26,27,0.04), 0 28px 70px rgba(24,26,27,0.08)",
        lift: "0 20px 50px rgba(24,26,27,0.10)",
        glow: "0 12px 32px rgba(31,92,78,0.18)",
        inset: "inset 0 1px 0 rgba(255,255,255,0.9)",
      },
      transitionTimingFunction: {
        fluid: "cubic-bezier(0.32, 0.72, 0, 1)",
        spring: "cubic-bezier(0.34, 1.4, 0.64, 1)",
      },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translateY(24px)", filter: "blur(6px)" },
          to: { opacity: "1", transform: "translateY(0)", filter: "blur(0)" },
        },
        shimmer: {
          "100%": { transform: "translateX(100%)" },
        },
        "float-slow": {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-10px)" },
        },
        "spin-slow": {
          to: { transform: "rotate(360deg)" },
        },
      },
      animation: {
        "fade-up": "fade-up 900ms cubic-bezier(0.32,0.72,0,1) both",
        shimmer: "shimmer 1.8s infinite",
        "float-slow": "float-slow 9s ease-in-out infinite",
        "spin-slow": "spin-slow 900ms linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
