import { extensionOf, safeName } from "./filename.mjs";

export class UploadHandler {
  constructor(name, options = {}) {
    const { extensions = [], maxBytes = Infinity, folder = name } = options;
    this.name = name;
    this.extensions = new Set(
      extensions.map((ext) => (ext.startsWith(".") ? ext.slice(1) : ext).toLowerCase()),
    );
    this.maxBytes = maxBytes;
    this.folder = folder;
  }

  accepts(file) {
    const ext = extensionOf(file.name);
    if (ext === null || !this.extensions.has(ext)) {
      return false;
    }
    return file.size <= this.maxBytes;
  }

  destination(file) {
    return `${this.folder}/${safeName(file.name)}`;
  }

  async store(file, sink) {
    const key = this.destination(file);
    await sink.put(key, file);
    return key;
  }
}
