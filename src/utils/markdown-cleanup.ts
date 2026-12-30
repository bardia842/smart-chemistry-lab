// Cleanup of ChatGPT-guest style markup leakage before rendering.
//
// The guest model answers in ChatGPT's own rich dialect ("Intelligent UI"),
// not plain Markdown: component widgets (<box>, <row>, <grid>, <card>,
// <AsyncImage>, <Chart>), inline citations (<Cite ref="turn0search1"/>,
// <Entity value="..."/>, <Link url="..." title="..."/>), unfenced
// <CodeBlock> content, private-use-area citation markers (U+E200...), native
// math delimiters \(...\) / \[...\], bare bracket equations
// ([2H_2O_2 \rightarrow ...]), and tables collapsed onto a single line.
// ChatGPT's app turns all of that into rich UI; for us the contract is:
// GFM (remark-gfm) + $...$/$$...$$ math (remark-math/KaTeX), with every
// leaked construct reduced to its text/link/code equivalent — never shown
// raw. Fence-aware: fenced code blocks (incl. ```scl-actions JSON) are
// never touched.

const SUB_MAP: Record<string, string> = {
  "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
  "+": "₊", "-": "₋", "=": "₌", "(": "₍", ")": "₎",
  a: "ₐ", e: "ₑ", o: "ₒ", x: "ₓ", h: "ₕ", k: "ₖ", l: "ₗ", m: "ₘ", n: "ₙ", p: "ₚ", s: "ₛ", t: "ₜ",
};

const SUP_MAP: Record<string, string> = {
  "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
  "+": "⁺", "-": "⁻", "=": "⁼", "(": "⁽", ")": "⁾", n: "ⁿ", i: "ⁱ",
};

function mapChars(text: string, map: Record<string, string>): string | null {
  let out = "";
  for (const ch of text) {
    const mapped = map[ch];
    if (!mapped) return null;
    out += mapped;
  }
  return out;
}

/** Rebuild a GFM table from a single collapsed line like
 *  "| نام | مقدار | |---|---|---| | a | b | c | ..." (model collapsed the
 *  row newlines). Only fires when a real separator cell is present. */
function repairInlineTables(text: string): string {
  const isSep = (cell: string) => /^:?-{2,}:?$/.test(cell);
  return text
    .split("\n")
    .map((line) => {
      if (!line.includes("|") || !line.includes("---")) return line;
      const cells = line.split("|").map((c) => c.trim());
      while (cells.length && cells[0] === "") cells.shift();
      while (cells.length && cells[cells.length - 1] === "") cells.pop();
      const sepIdx = cells.findIndex(isSep);
      if (sepIdx < 1) return line;
      const header = cells.slice(0, sepIdx).filter((c) => c !== "");
      if (header.length < 2) return line;
      const rest = cells.slice(sepIdx + 1).filter((c) => c !== "" && !isSep(c));
      if (rest.length < header.length) return line;
      const rows: string[][] = [];
      for (let i = 0; i < rest.length; i += header.length) {
        const row = rest.slice(i, i + header.length);
        while (row.length < header.length) row.push("");
        rows.push(row);
      }
      const fmt = (r: string[]) => `| ${r.join(" | ")} |`;
      return [fmt(header), `| ${header.map(() => "---").join(" | ")} |`, ...rows.map(fmt)].join("\n");
    })
    .join("\n");
}

function cleanSegment(text: string): string {
  let t = text;
  // --- ChatGPT citation plumbing -------------------------------------------------
  t = t.replace(/【\d+:\d+†L\d+(?:-\d+)?】/g, "");
  t = t.replace(/turn\d+search\d+/g, "");
  t = t.replace(/<(?:Cite|MemoryCite|FileCite)\b[^>]*\/?>/gi, "");
  // Private-use-area markers from older ChatGPT exports:
  // U+E200 <kind> U+E202 <ref> U+E201 — drop markers and ref payloads.
  t = t.replace(/[\uE000-\uF8FF]+/g, " ");
  t = t.replace(/\b(?:cite|entity|url|filecite|image_group|genui)\s+turn\d+[a-z]*\d*\b/gi, "");
  t = t.replace(/\bturn\d+(?:search|view|image|genui|file)\d+\b/gi, "");
  // --- ChatGPT rich widgets -> markdown equivalents ------------------------------
  t = t.replace(/<svg\b[\s\S]*?<\/svg>/gi, "");
  t = t.replace(/<CodeBlock\b[^>]*>([\s\S]*?)<\/CodeBlock>/gi, (_m, inner: string) => {
    const lang = /language="([^"]*)"/.exec(_m)?.[1] ?? "";
    return `\n\n\`\`\`${lang}\n${inner.trim()}\n\`\`\`\n\n`;
  });
  t = t.replace(/<Entity\b[^>]*\bvalue="([^"]*)"[^>]*\/?>/gi, (_m, value: string) => value);
  t = t.replace(/<Link\b[^>]*\/?>/gi, (m) => {
    const url = /url="([^"]*)"/.exec(m)?.[1] ?? "";
    const title = /title="([^"]*)"/.exec(m)?.[1] ?? url;
    return url ? `[${title}](${url})` : title;
  });
  t = t.replace(/<br\s*\/?>/gi, "\n");
  t = t.replace(/<sub>([^<]+)<\/sub>/gi, (_m, inner: string) => mapChars(inner.trim(), SUB_MAP) ?? inner);
  t = t.replace(/<sup>([^<]+)<\/sup>/gi, (_m, inner: string) => mapChars(inner.trim(), SUP_MAP) ?? inner);
  t = t.replace(/<title[^>]*>([\s\S]*?)<\/title>/gi, (_m, inner: string) => `\n\n## ${inner.trim()}\n\n`);
  t = t.replace(/<caption[^>]*>([\s\S]*?)<\/caption>/gi, (_m, inner: string) => `\n\n*${inner.trim()}*\n\n`);
  t = t.replace(/<text\b[^>]*weight="(bold|bolder|italic)"[^>]*>([\s\S]*?)<\/text>/gi, (_m, weight: string, inner: string) =>
    weight.startsWith("bold") ? `**${inner}**` : `*${inner}*`,
  );
  t = t.replace(/<list-item\b[^>]*>/gi, "\n- ");
  t = t.replace(/<divider\b[^>]*\/?>/gi, "\n\n---\n\n");
  t = t.replace(/<table-cell\b[^>]*>([\s\S]*?)<\/table-cell>/gi, (_m, inner: string) => ` ${inner.trim()} |`);
  t = t.replace(/<table-row\b[^>]*>/gi, "\n| ");
  // Strip any remaining HTML / component tags, keeping inner text.
  t = t.replace(/<\/?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*)?\/?>/g, "");
  // Fragments left when a leading '<' was visually eaten (bidi): "box gap={2}>".
  t = t.replace(/(^|\n)\s*(?:box|row|grid|card|AsyncImage|title|image)\b[^>\n]*>/g, "$1");
  // --- Math -----------------------------------------------------------------------
  // ChatGPT-native delimiters -> remark-math delimiters.
  t = t.replace(/\\\[([\s\S]*?)\\\]/g, (_m, inner: string) => `\n\n$$${inner.trim()}$$\n\n`);
  t = t.replace(/\\\(([\s\S]*?)\\\)/g, (_m, inner: string) => `$${inner.trim()}$`);
  // Bare bracket equations: [2H_2O_2 \rightarrow 2H_2O + O_2]
  t = t.replace(/\[([^\[\]\n]{2,}?)\]/g, (whole, inner: string) => {
    const hasTex = /\\(rightarrow|to|Rightarrow|leftarrow|frac|times|cdot|approx|infty|Delta|mu|nu|alpha|beta|gamma|theta|lambda|sigma|phi|omega)/.test(inner);
    const hasSub = /[A-Za-z0-9]_\{?\d/.test(inner) || /\^\{?\d/.test(inner);
    return hasTex || hasSub ? `$$${inner.trim()}$$` : whole;
  });
  // --- Tables collapsed onto one line ---------------------------------------------
  t = repairInlineTables(t);
  return t;
}

export function cleanAssistantMarkdown(content: string): string {
  if (!content) return content;
  const parts = content.split(/(```[\s\S]*?```)/g);
  return parts.map((part, index) => (index % 2 === 1 ? part : cleanSegment(part))).join("");
}
