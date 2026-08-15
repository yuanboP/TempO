import { Span } from "./span.mjs";

export function parseTrace(records) {
  const entries = new Map();
  for (const record of records) {
    const span = new Span(
      record.name,
      record.service,
      record.start,
      record.end,
      record.status ?? "ok",
    );
    entries.set(record.id, { span, parent: record.parent ?? null });
  }
  let root = null;
  for (const { span, parent } of entries.values()) {
    if (parent === null) {
      if (root !== null) throw new Error("trace has more than one root span");
      root = span;
      continue;
    }
    const owner = entries.get(parent);
    if (owner === undefined) throw new Error(`unknown parent span: ${parent}`);
    owner.span.addChild(span);
  }
  if (root === null) throw new Error("trace has no root span");
  return root;
}
