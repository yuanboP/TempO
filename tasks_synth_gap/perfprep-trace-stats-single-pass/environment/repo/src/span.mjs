export class Span {
  #children = [];

  constructor(name, service, start, end, status = "ok") {
    this.name = name;
    this.service = service;
    this.start = start;
    this.end = end;
    this.status = status;
  }

  addChild(span) {
    this.#children.push(span);
  }

  childSpans() {
    return this.#children;
  }

  duration() {
    return this.end - this.start;
  }
}
