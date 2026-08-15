// Poll a command on a host.

import { uplink } from "./uplink.mjs";

const sleep = (ms) => new Promise((res) => setTimeout(res, ms));

export async function* watch(host, command, { interval = 5000, ...opts } = {}) {
  for (;;) {
    const conn = await uplink(host, opts);
    const session = await conn.openSession();
    try {
      yield await session.exec(command);
    } finally {
      await session.close();
    }
    await sleep(interval);
  }
}
