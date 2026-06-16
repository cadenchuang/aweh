/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: {
          0: "#FFFDF9",
          50: "#FBF7F0",
          100: "#F4EEE3",
          200: "#EAE2D4",
          300: "#E0D6C5",
          400: "#CABEAA",
        },
        ink: {
          900: "#201C16",
          700: "#463F35",
          500: "#6B6253",
          400: "#8E8473",
          300: "#B4AB99",
        },
        pine: {
          500: "#1E5C45",
          600: "#1B5740",
          700: "#15452F",
        },
        honey: {
          500: "#C8842B",
          100: "#FBEFD9",
        },
        feedback: {
          warningBg: "#FEF3E7",
          warningBorder: "#F0D4AD",
          warningText: "#92400E",
          success: "#3D7C47",
          danger: "#9B2C2C",
        },
      },
      fontFamily: {
        serif: ['"Lora"', "Georgia", "serif"],
        sans: ['"Inter"', "system-ui", "sans-serif"],
        wordmark: ['"Georgia"', "serif"],
        mono: ['"SFMono-Regular"', "Menlo", "Consolas", "monospace"],
      },
      borderRadius: {
        xs: "4px",
        sm: "6px",
        md: "8px",
        lg: "12px",
        xl: "16px",
        pill: "9999px",
      },
      boxShadow: {
        subtle: "0 1px 3px rgba(32,28,22,0.06)",
      },
      keyframes: {
        "dot-bounce": {
          "0%, 80%, 100%": { transform: "translateY(0)", opacity: "0.4" },
          "40%": { transform: "translateY(-4px)", opacity: "1" },
        },
        "fade-in": {
          "0%": { opacity: "0", transform: "translateY(6px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "slide-in": {
          "0%": { transform: "translateX(100%)" },
          "100%": { transform: "translateX(0)" },
        },
      },
      animation: {
        "dot-bounce": "dot-bounce 1.4s infinite ease-in-out both",
        "fade-in": "fade-in 0.3s ease-out",
        "slide-in": "slide-in 0.25s ease-out",
      },
    },
  },
  plugins: [],
};
