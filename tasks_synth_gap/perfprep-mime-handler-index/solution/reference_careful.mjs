import io

PATH = "src/pipeline.mjs"

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

head_old = "export class UnroutableUploadError extends Error {"
head_new = """import { extensionOf } from "./filename.mjs";
import { panelSections } from "./settings.mjs";

export class UnroutableUploadError extends Error {"""
assert src.count(head_old) == 1
src = src.replace(head_old, head_new)

anchor = """    return handler.store(file, sink);
  }
}
"""
method = """    return handler.store(file, sink);
  }

  sortUploads(files) {
    if (!Array.isArray(files)) {
      throw new TypeError("files must be an array");
    }
    const buckets = new Map();
    for (const handler of this.handlers) {
      buckets.set(handler.name, []);
    }
    const sections = panelSections(this);
    for (const file of files) {
      const ext = extensionOf(file.name);
      if (ext === null) {
        continue;
      }
      for (const handler of sections.get(ext) ?? []) {
        if (handler.accepts(file)) {
          buckets.get(handler.name).push(file);
        }
      }
    }
    return buckets;
  }
}
"""
assert src.count(anchor) == 1
src = src.replace(anchor, method)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("careful edit applied")
