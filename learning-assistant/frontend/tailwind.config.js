/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: ["class", '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        paper: "rgb(var(--paper) / <alpha-value>)", surface: "rgb(var(--surface) / <alpha-value>)",
        sunk: "rgb(var(--sunk) / <alpha-value>)", ink: "rgb(var(--ink) / <alpha-value>)",
        muted: "rgb(var(--muted) / <alpha-value>)", line: "rgb(var(--line) / <alpha-value>)",
        teal: { DEFAULT: "rgb(var(--teal) / <alpha-value>)", soft: "rgb(var(--teal-soft) / <alpha-value>)" },
        blue: { DEFAULT: "rgb(var(--blue) / <alpha-value>)" },
        coral: { DEFAULT: "rgb(var(--coral) / <alpha-value>)", soft: "rgb(var(--coral-soft) / <alpha-value>)" },
        warn: "rgb(var(--warn) / <alpha-value>)", bad: "rgb(var(--bad) / <alpha-value>)", good: "rgb(var(--good) / <alpha-value>)",
      },
      fontFamily: { sans: ['"Figtree Variable"', "system-ui", "sans-serif"], serif: ['"Fraunces Variable"', "Georgia", "serif"], mono: ['"JetBrains Mono Variable"', "ui-monospace", "monospace"] },
    },
  },
  plugins: [],
};
