import pathlib

fleet = """// Check one command across a set of hosts.

import { run } from "./run.mjs";

export async function fleetCheck(hosts, command, opts = {}) {
  const results = [];
  for (const host of hosts) {
    const out = await run(host, command, opts);
    results.push({ host, code: out.code, stdout: out.stdout, stderr: out.stderr });
  }
  return results;
}
"""

pathlib.Path("src/fleet.mjs").write_text(fleet)

index = pathlib.Path("src/index.mjs")
index.write_text(index.read_text() + 'export { fleetCheck } from "./fleet.mjs";\n')
