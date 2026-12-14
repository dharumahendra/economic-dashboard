// Mirrors the @theme tokens in app/globals.css for Recharts, which renders SVG
// attributes that can't resolve CSS variables.
export const palette = {
  paper: "#EEF1EF",
  surface: "#FBFCFB",
  ink: "#13232E",
  inkSoft: "#4F5E67",
  rule: "#D3DAD6",
  grid: "#E3E8E5",
  // De-emphasised series drawn behind the one the reader selected.
  context: "#A9B3AE",
} as const;

export const axisTick = { fill: palette.inkSoft, fontSize: 12 };
