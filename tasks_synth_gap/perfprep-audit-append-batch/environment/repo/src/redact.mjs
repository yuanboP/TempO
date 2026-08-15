// Field scrubbing for entries leaving the trust boundary.

const MASK = "[redacted]";

export function redact(entry, fields) {
  const details = { ...entry.details };
  for (const field of fields) {
    if (field in details) details[field] = MASK;
  }
  return { ...entry, details };
}

export function redactAll(entries, fields) {
  return entries.map((entry) => redact(entry, fields));
}
