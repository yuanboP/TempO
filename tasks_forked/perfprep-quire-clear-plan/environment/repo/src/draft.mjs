
export class UnknownDraft extends Error {}

export class Draft {
  constructor(id, stored, fields, loadedBlank) {
    this.id = id;
    this.stored = stored;
    this.fields = fields;
    this.loadedBlank = loadedBlank;
  }

  storedFields() {
    const out = {};
    for (const chunk of this.stored.split("&")) {
      if (chunk === "") continue;
      const cut = chunk.indexOf("=");
      const key = cut < 0 ? chunk : chunk.slice(0, cut);
      const raw = cut < 0 ? "" : chunk.slice(cut + 1);
      let value = "";
      for (let i = 0; i < raw.length; i += 1) {
        const ch = raw[i];
        if (ch === "+") value += " ";
        else if (ch === "%") {
          value += String.fromCharCode(parseInt(raw.slice(i + 1, i + 3), 16));
          i += 2;
        } else value += ch;
      }
      out[key] = value;
    }
    return out;
  }

  set(key, value) {
    this.fields[key] = value;
    return this;
  }

  clear() {
    this.fields = {};
    return this;
  }

  blank() {
    return Object.keys(this.fields).length === 0;
  }
}
