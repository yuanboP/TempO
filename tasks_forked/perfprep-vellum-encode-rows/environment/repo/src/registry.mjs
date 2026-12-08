
import { UnknownShape } from "./shape.mjs";

export class Registry {
  constructor() {
    this.shapes = new Map();
    this.plans = new Map();
  }

  register(shape) {
    this.shapes.set(shape.name, shape);
    this.plans.set(shape.name, shape.walk());
    return this;
  }

  shape(name) {
    const shape = this.shapes.get(name);
    if (shape === undefined) throw new UnknownShape(name);
    return shape;
  }

  planFor(name) {
    const plan = this.plans.get(name);
    if (plan === undefined) throw new UnknownShape(name);
    return plan;
  }

  names() {
    return [...this.shapes.keys()];
  }
}
