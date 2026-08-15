export class UnroutableUploadError extends Error {
  constructor(file) {
    super(`no handler accepts ${file.name}`);
    this.name = "UnroutableUploadError";
    this.file = file;
  }
}

export class Pipeline {
  constructor() {
    this.handlers = [];
  }

  register(handler) {
    if (this.handlers.some((existing) => existing.name === handler.name)) {
      throw new Error(`duplicate handler name: ${handler.name}`);
    }
    this.handlers.push(handler);
    return handler;
  }

  dispatch(file) {
    for (const handler of this.handlers) {
      if (handler.accepts(file)) {
        return handler;
      }
    }
    return null;
  }

  async ingest(file, sink) {
    const handler = this.dispatch(file);
    if (handler === null) {
      throw new UnroutableUploadError(file);
    }
    return handler.store(file, sink);
  }
}
