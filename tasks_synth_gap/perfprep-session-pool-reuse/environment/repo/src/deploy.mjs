// Roll a script out to a host step by step.

import { Connection } from "./connection.mjs";

export async function deploy(host, steps, opts = {}) {
  const conn = new Connection(host, opts);
  await conn.open();
  try {
    const results = [];
    for (const step of steps) {
      const session = await conn.openSession();
      let out;
      try {
        out = await session.exec(step);
      } finally {
        await session.close();
      }
      results.push(out);
      if (out.code !== 0) break;
    }
    return results;
  } finally {
    await conn.close();
  }
}
