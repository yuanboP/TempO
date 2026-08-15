export function formatSummary(config) {
  const lines = [];
  const protocols = [...config.sections.keys()].sort();
  for (const protocol of protocols) {
    const section = config.sections.get(protocol);
    lines.push(protocol + " (" + section.length + ")");
    for (const rule of section) {
      lines.push("  " + rule);
    }
  }
  return lines.join("\n");
}
