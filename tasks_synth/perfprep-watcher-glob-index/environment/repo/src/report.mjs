
// The `globwatch --list` output.

export function groups(registry) {
  const out = [];
  for (const [extension, watchers] of registry.byExtension) {
    out.push({ extension, names: watchers.map((watcher) => watcher.name) });
  }
  out.sort((a, b) => (a.extension < b.extension ? -1 : 1));
  return out;
}

export function render(registry) {
  return groups(registry)
    .map((group) => `${group.extension}: ${group.names.join(", ")}`)
    .join("\n");
}
