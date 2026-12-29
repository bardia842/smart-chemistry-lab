function hexToRgb(value: string): [number, number, number] {
  const clean = value.replace("#", "");
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ];
}

function rgbToHex(rgb: [number, number, number]): string {
  return "#" + rgb.map((c) => Math.max(0, Math.min(255, Math.round(c))).toString(16).padStart(2, "0")).join("");
}

export function indicatorColor(ph: number, indicator: string): string {
  const key = (indicator || "universal").toLowerCase();
  if (key === "none") return "#38bdf8";
  if (key === "phenolphthalein") return ph < 8.2 ? "#f1f3f5" : "#f783ac";
  if (key === "methyl_orange") {
    if (ph < 3.1) return "#e03131";
    if (ph < 4.4) return "#f08c00";
    return "#ffd43b";
  }
  if (key === "bromothymol_blue") {
    if (ph < 6.0) return "#fab005";
    if (ph < 7.6) return "#94d3a2";
    return "#1971c2";
  }
  if (key === "litmus") {
    if (ph < 4.5) return "#e03131";
    if (ph > 8.3) return "#1971c2";
    return "#9775fa";
  }
  const stops: [number, string][] = [
    [0, "#e03131"],
    [3, "#f76707"],
    [5, "#fab005"],
    [7, "#51cf66"],
    [9, "#339af0"],
    [11, "#9775fa"],
    [14, "#862e9c"],
  ];
  if (ph <= stops[0][0]) return stops[0][1];
  if (ph >= stops[stops.length - 1][0]) return stops[stops.length - 1][1];
  for (let i = 0; i < stops.length - 1; i += 1) {
    const [p0, c0] = stops[i];
    const [p1, c1] = stops[i + 1];
    if (ph >= p0 && ph <= p1) {
      const t = (ph - p0) / (p1 - p0);
      const a = hexToRgb(c0);
      const b = hexToRgb(c1);
      return rgbToHex([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]);
    }
  }
  return "#ffffff";
}

export function phZoneColor(ph: number): string {
  if (ph < 3) return "#e03131";
  if (ph < 6) return "#f08c00";
  if (ph <= 8) return "#2f9e44";
  if (ph <= 11) return "#1971c2";
  return "#862e9c";
}
