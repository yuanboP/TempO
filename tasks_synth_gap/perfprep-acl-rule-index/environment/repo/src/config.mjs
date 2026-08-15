import { Rule } from "./rule.mjs";

export class FirewallConfig {
  #rules = [];
  #sections = new Map();

  add(rule) {
    if (this.#rules.some((r) => r.seq === rule.seq)) {
      throw new Error("duplicate seq " + rule.seq);
    }
    this.#rules.push(rule);
    this.#rules.sort((a, b) => a.seq - b.seq);
    let section = this.#sections.get(rule.protocol);
    if (!section) this.#sections.set(rule.protocol, (section = []));
    section.push(rule);
    section.sort((a, b) => a.seq - b.seq);
    return this;
  }

  remove(seq) {
    const at = this.#rules.findIndex((r) => r.seq === seq);
    if (at === -1) return false;
    const [rule] = this.#rules.splice(at, 1);
    const section = this.#sections.get(rule.protocol);
    section.splice(section.indexOf(rule), 1);
    if (section.length === 0) this.#sections.delete(rule.protocol);
    return true;
  }

  get rules() {
    return this.#rules;
  }

  get sections() {
    return this.#sections;
  }

  match(packet) {
    for (const rule of this.#rules) {
      if (rule.matches(packet)) return rule;
    }
    return null;
  }

  evaluate(packet) {
    const rule = this.match(packet);
    return rule ? rule.action : "accept";
  }

  static load(text) {
    const config = new FirewallConfig();
    for (const line of text.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      config.add(Rule.parse(trimmed));
    }
    return config;
  }
}
