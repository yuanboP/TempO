// Live links to capstand hosts.

import { Connection } from "./connection.mjs";

const live = new Map();

export async function uplink(host, opts = {}) {
  const held = live.get(host);
  if (held) {
    try {
      const conn = await held;
      if (!conn.closed) return conn;
    } catch {}
  }
  const conn = new Connection(host, opts);
  const opening = conn.open().then(() => conn);
  live.set(host, opening);
  try {
    return await opening;
  } catch (err) {
    if (live.get(host) === opening) live.delete(host);
    throw err;
  }
}

export async function dropUplinks() {
  const held = [...live.values()];
  live.clear();
  for (const opening of held) {
    try {
      const conn = await opening;
      await conn.close();
    } catch {}
  }
}
