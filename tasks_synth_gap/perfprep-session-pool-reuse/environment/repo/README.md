# capstan

Client for the capstand remote-execution agent: run commands, roll scripts
out, and watch hosts over its length-prefixed JSON wire protocol.

## Usage

    import { run, deploy, watch } from "capstan";

    const out = await run("web-1.internal", "systemctl is-active nginx");

    await deploy("web-1.internal", [
      "tar -xzf /tmp/release.tgz -C /srv/app",
      "systemctl restart app",
    ]);

    for await (const beat of watch("db-1.internal", "pg_isready", { interval: 10000 })) {
      console.log(beat.stdout);
    }

By default the client dials TCP port 8022. Pass `transport` to dial some
other way, and `user` to authenticate as someone other than root.
