import("node:fs").then((fs) => {
  const source = `export function dropReport(config, packets) {
  if (!Array.isArray(packets)) throw new TypeError("packets must be an array");
  const hits = new Map();
  for (const packet of packets) {
    const rule = config.match(packet);
    if (rule && rule.action === "drop") {
      let list = hits.get(rule);
      if (!list) hits.set(rule, (list = []));
      list.push(packet);
    }
  }
  return new Map([...hits.entries()].sort((a, b) => a[0].seq - b[0].seq));
}
`;
  fs.writeFileSync("src/report.mjs", source);
  const index = fs.readFileSync("src/index.mjs", "utf8");
  fs.writeFileSync("src/index.mjs", index + 'export { dropReport } from "./report.mjs";\n');
});
