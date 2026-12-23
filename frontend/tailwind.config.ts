import type { Config } from "tailwindcss";

const token = (name: string) => `var(--color-${name})`;

export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: ["selector", '[data-theme="dark"]'],
  theme: {
    // Only two radii exist: large containers are rounded, everything else is square.
    borderRadius: { none: "0", panel: "18px", row: "12px" },
    boxShadow: { none: "none" },
    extend: {
      colors: {
        background: token("background"),
        surface: token("surface"),
        "surface-alt": token("surface-alt"),
        card: token("card"),
        foreground: token("foreground"),
        muted: token("muted"),
        border: token("border"),
        primary: token("primary"),
        "primary-hover": token("primary-hover"),
        "primary-fg": token("primary-fg"),
        accent: token("accent"),
        "accent-fg": token("accent-fg"),
        danger: token("danger"),
      },
    },
  },
  plugins: [],
} satisfies Config;
