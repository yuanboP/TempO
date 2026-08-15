// Run one command on one host.

import { Connection } from "./connection.mjs";

export async function run(host, command, opts = {}) {
  const conn = new Connection(host, opts);
  await conn.open();
  try {
    const session = await conn.openSession();
    try {
      return await session.exec(command);
    } finally {
      await session.close();
    }
  } finally {
    await conn.close();
  }
}
