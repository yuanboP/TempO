import { readFileSync, writeFileSync } from "node:fs";

const path = "src/client.mjs";
const anchor = "  get(key) {";
const method = `  async warmUp(keys) {
    if (!Array.isArray(keys)) throw new TypeError("keys must be an array");
    const values = [];
    for (const key of keys) values.push(await this.get(key));
    return values;
  }

`;

let source = readFileSync(path, "utf8");
if (!source.includes(anchor)) throw new Error("anchor not found in " + path);
source = source.replace(anchor, method + anchor);
writeFileSync(path, source);
console.log("added warmUp to " + path);
