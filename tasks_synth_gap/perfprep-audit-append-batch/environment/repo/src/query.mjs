// Filters over decoded audit entries.

export function byActor(entries, actor) {
  return entries.filter((entry) => entry.actor === actor);
}

export function byAction(entries, action) {
  return entries.filter((entry) => entry.action === action);
}

export function between(entries, start, end) {
  return entries.filter((entry) => entry.ts >= start && entry.ts < end);
}
