# ledgerline

Append-only audit log stored as line-delimited JSON, with segment rotation.

```js
import { AuditLog, rotate, absorb, byActor } from "ledgerline";

const log = new AuditLog("/var/log/app/audit.log");
log.record({ actor: "alice", action: "login", details: { ip: "10.0.0.5" } });

rotate(log, "/var/log/app/audit.2026-08.log");   // move the live file aside
absorb(log, "/var/log/app/audit.2026-07.log");   // fold an old segment back in

const mine = byActor(log.entries(), "alice");
```

Run the tests with `npm test`.
