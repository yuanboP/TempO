
// The surface.

export class Surface {
  constructor() {
    this.elements = new Map();
    this.paints = 0;
  }

  commit(writes) {
    this.paints += 1;
    for (const write of writes) {
      let element = this.elements.get(write.id);
      if (element === undefined) {
        element = { id: write.id, text: "", styles: {} };
        this.elements.set(write.id, element);
      }
      if (write.kind === "text") element.text = write.value;
      else element.styles[write.property] = write.value;
    }
    return writes.length;
  }

  element(id) {
    return this.elements.get(id);
  }

  ids() {
    return [...this.elements.keys()];
  }
}
