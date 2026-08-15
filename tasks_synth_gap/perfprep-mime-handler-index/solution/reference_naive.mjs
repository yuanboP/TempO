import io

PATH = "src/pipeline.mjs"

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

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
      buckets.set(handler.name, files.filter((file) => handler.accepts(file)));
    }
    return buckets;
  }
}
"""
assert src.count(anchor) == 1
src = src.replace(anchor, method)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
print("naive edit applied")
