export class MemorySink {
  constructor() {
    this.objects = new Map();
  }

  async put(key, file) {
    if (this.objects.has(key)) {
      throw new Error(`key exists: ${key}`);
    }
    this.objects.set(key, { name: file.name, size: file.size });
    return key;
  }

  has(key) {
    return this.objects.has(key);
  }

  keys() {
    return [...this.objects.keys()];
  }
}
