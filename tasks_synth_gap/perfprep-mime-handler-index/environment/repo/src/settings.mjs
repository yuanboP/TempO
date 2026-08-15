function formatBytes(count) {
  if (count < 1024) {
    return `${count} B`;
  }
  if (count < 1024 * 1024) {
    return `${(count / 1024).toFixed(1)} KiB`;
  }
  return `${(count / (1024 * 1024)).toFixed(1)} MiB`;
}

export function panelSections(pipeline) {
  const sections = new Map();
  for (const handler of pipeline.handlers) {
    for (const ext of handler.extensions) {
      if (!sections.has(ext)) {
        sections.set(ext, []);
      }
      sections.get(ext).push(handler);
    }
  }
  return new Map([...sections.entries()].sort(([a], [b]) => (a < b ? -1 : 1)));
}

export function settingsRows(pipeline) {
  const rows = [];
  for (const [ext, handlers] of panelSections(pipeline)) {
    const labels = handlers.map((handler) =>
      handler.maxBytes === Infinity
        ? handler.name
        : `${handler.name} (up to ${formatBytes(handler.maxBytes)})`,
    );
    rows.push(`.${ext} - ${labels.join(", ")}`);
  }
  return rows;
}
