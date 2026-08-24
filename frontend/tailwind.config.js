module.exports = {
  content: ["./src/**/*.{js,jsx}", "./public/index.html"],
  theme: {
    extend: {
      fontFamily: {
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"],
        display: ["'Archivo'", "system-ui", "sans-serif"],
      },
      colors: {
        term: {
          bg: "#08090b",
          panel: "#0e1013",
          rail: "#121519",
          line: "#1e232b",
          amber: "#ffb000",
          gold: "#f0c14b",
          buy: "#2ee59d",
          sell: "#ff4d4d",
          neutral: "#8b949e",
          cyan: "#38d0e8",
        },
      },
      keyframes: {
        ticker: { "0%": { transform: "translateX(0)" }, "100%": { transform: "translateX(-50%)" } },
        rise: { from: { opacity: 0, transform: "translateY(10px)" }, to: { opacity: 1, transform: "translateY(0)" } },
        scan: { "0%": { top: "0%" }, "100%": { top: "100%" } },
      },
      animation: {
        ticker: "ticker 40s linear infinite",
        rise: "rise .45s cubic-bezier(.2,.8,.2,1) both",
        scan: "scan 1.3s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
