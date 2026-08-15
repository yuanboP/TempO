import("node:fs").then((fs) => {
  const source = `export function dropReport(config, packets) {
  if (!Array.isArray(packets)) throw new TypeError("packets must be an array");
  const hits = new Map();
  for (const packet of packets) {
    const own = config.sections.get(packet.protocol) || [];
    const wild = config.sections.get("any") || [];
    let first = null;
    let i = 0;
    let j = 0;
    while (i < own.length || j < wild.length) {
      let candidate;
      if (j >= wild.length) candidate = own[i++];
      else if (i >= own.length) candidate = wild[j++];
      else candidate = own[i].seq < wild[j].seq ? own[i++] : wild[j++];
      if (candidate.matches(packet)) {
        first = candidate;
        break;
      }
    }
    if (first && first.action === "drop") {
      let list = hits.get(first);
      if (!list) hits.set(first, (list = []));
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
