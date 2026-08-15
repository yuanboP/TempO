const LINE = /^(\S+)\s+(\S+)\s+->\s+(\S+)$/;

function endpoint(text) {
  const at = text.lastIndexOf(":");
  if (at === -1) return { addr: text, port: null };
  return { addr: text.slice(0, at), port: Number(text.slice(at + 1)) };
}

export function parseCapture(text) {
  const packets = [];
  for (const line of text.split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const parts = trimmed.match(LINE);
    if (!parts) throw new Error("bad capture line: " + line);
    const src = endpoint(parts[2]);
    const dst = endpoint(parts[3]);
    packets.push({
      protocol: parts[1],
      src: src.addr,
      srcPort: src.port,
      dst: dst.addr,
      dstPort: dst.port,
    });
  }
  return packets;
}
