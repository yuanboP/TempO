export function makeSnippet(text, terms, radius = 40) {
  const source = String(text);
  const lower = source.toLowerCase();
  let best = -1;
  for (const term of terms) {
    const at = lower.indexOf(term);
    if (at !== -1 && (best === -1 || at < best)) best = at;
  }
  if (best === -1) return source.slice(0, radius * 2);
  const start = Math.max(0, best - radius);
  const end = Math.min(source.length, best + radius);
  let snippet = source.slice(start, end);
  if (start > 0) snippet = "…" + snippet;
  if (end < source.length) snippet = snippet + "…";
  return snippet;
}
