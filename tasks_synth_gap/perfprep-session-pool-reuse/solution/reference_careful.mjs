import pathlib

fleet = """// Check one command across a set of hosts.

import { uplink } from "./uplink.mjs";

export async function fleetCheck(hosts, command, opts = {}) {
  const results = [];
  for (const host of hosts) {
    const conn = await uplink(host, opts);
    const session = await conn.openSession();
    try {
      const out = await session.exec(command);
      results.push({ host, code: out.code, stdout: out.stdout, stderr: out.stderr });
    } finally {
      await session.close();
    }
  }
  return results;
}
"""

pathlib.Path("src/fleet.mjs").write_text(fleet)

index = pathlib.Path("src/index.mjs")
index.write_text(index.read_text() + 'export { fleetCheck } from "./fleet.mjs";\n')
