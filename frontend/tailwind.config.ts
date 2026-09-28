import type { Config } from "tailwindcss";
import typography from "@tailwindcss/typography";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        serif: ["var(--font-serif)", "Georgia", "serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      colors: {
        paper: "#F2EEE4",
        sheet: "#FFFDF8",
        ink: "#1B1A17",
        muted: "#6C675D",
        faint: "#A39D90",
        rule: "#D6CFBF",
        accent: { DEFAULT: "#D2461E", dark: "#A93815", soft: "#F6DDD2" },
        ok: "#2F6A3B",
        bad: "#B3261E",
      },
      keyframes: {
        blink: { "0%, 49%": { opacity: "1" }, "50%, 100%": { opacity: "0" } },
      },
      animation: {
        blink: "blink 1s steps(1) infinite",
      },
    },
  },
  plugins: [typography],
};

export default config;
