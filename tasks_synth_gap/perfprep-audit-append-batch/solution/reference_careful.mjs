import pathlib

PERMISSIONS = r"""// Permission-change recording.
import { appendFileSync } from "node:fs";
import { formatLine, stamp } from "./entry.mjs";

const FIELDS = ["subject", "permission", "from", "to"];

export function recordPermissionChanges(log, actor, changes) {
  if (typeof actor !== "string" || actor.length === 0) {
    throw new TypeError("actor must be a non-empty string");
  }
  const entries = changes.map((change) => {
    for (const field of FIELDS) {
      if (typeof change[field] !== "string") {
        throw new TypeError("change." + field + " must be a string");
      }
    }
    return stamp({
      actor,
      action: "permission.change",
      details: {
        subject: change.subject,
        permission: change.permission,
        from: change.from,
        to: change.to,
      },
    });
  });
  if (entries.length === 0) return 0;
  const block = entries.map(formatLine).join("\n") + "\n";
  log.lock.acquire();
  try {
    appendFileSync(log.path, block);
  } finally {
    log.lock.release();
  }
  return entries.length;
}
"""

pathlib.Path("src/permissions.mjs").write_text(PERMISSIONS)

index = pathlib.Path("src/index.mjs")
text = index.read_text()
if "permissions.mjs" not in text:
    index.write_text(text + 'export { recordPermissionChanges } from "./permissions.mjs";\n')
