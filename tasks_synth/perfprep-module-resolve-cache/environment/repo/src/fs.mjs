
// The filesystem.

export class FileSystem {
  constructor(files) {
    this.files = new Map(Object.entries(files));
  }

  exists(path) {
    return this.files.has(path);
  }

  read(path) {
    return this.files.get(path);
  }

  paths() {
    return [...this.files.keys()];
  }
}
