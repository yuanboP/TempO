// Wire format for audit entries.

export function checkEntry(entry) {
  if (entry === null || typeof entry !== "object") {
    throw new TypeError("entry must be an object");
  }
  if (typeof entry.actor !== "string" || entry.actor.length === 0) {
    throw new TypeError("entry.actor must be a non-empty string");
  }
  if (typeof entry.action !== "string" || entry.action.length === 0) {
    throw new TypeError("entry.action must be a non-empty string");
  }
  if (entry.details !== undefined && (entry.details === null || typeof entry.details !== "object")) {
    throw new TypeError("entry.details must be an object");
  }
}

export function stamp(entry) {
  return {
    ts: Number.isFinite(entry.ts) ? entry.ts : Date.now(),
    actor: entry.actor,
    action: entry.action,
    details: entry.details ?? {},
  };
}

export function formatLine(entry) {
  return JSON.stringify({
    ts: entry.ts,
    actor: entry.actor,
    action: entry.action,
    details: entry.details,
  });
}

export function parseLine(line) {
  const entry = JSON.parse(line);
  checkEntry(entry);
  return entry;
}
