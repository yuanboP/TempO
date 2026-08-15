# aclkit

Small toolkit for ordered packet-filter configurations. Rules carry a sequence
number and are evaluated first-match-wins; the toolkit parses rule text,
evaluates packets, renders per-protocol summaries, and reads capture logs.

```js
import { FirewallConfig, parseCapture, formatSummary } from "./src/index.mjs";

const config = FirewallConfig.load(`
  10 accept tcp 10.0.0.0/8 any port 22
  20 drop tcp any any port 22
  30 drop udp any any
`);

const [packet] = parseCapture("tcp 172.16.0.9:40100 -> 8.8.8.8:22");
config.evaluate(packet); // "drop"
console.log(formatSummary(config));
```
