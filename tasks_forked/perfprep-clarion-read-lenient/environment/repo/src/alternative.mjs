
export class Alternative {
  constructor(label, name, read) {
    this.label = label;
    this.name = name;
    this.read = read;
  }
}

export class NoAlternative extends Error {}
export class Ambiguous extends Error {}
