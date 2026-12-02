import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: "#06080D",
          900: "#0A0E17",
          850: "#0F1522",
          800: "#141C2E",
          700: "#1E2942",
        },
        gold: {
          400: "#E2B96B",
          500: "#C99A45",
        },
        cyber: {
          cyan: "#38BDF8",
          emerald: "#10B981",
          amber: "#F59E0B",
          crimson: "#F43F5E",
        },
      },
      fontFamily: {
        sans: ["var(--font-ui)", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        luxury: "0 18px 45px -15px rgba(0, 0, 0, 0.72), inset 0 1px 0 0 rgba(255, 255, 255, 0.05)",
      },
    },
  },
  plugins: [],
} satisfies Config;
