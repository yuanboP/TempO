# spanlens

A small viewer toolkit for distributed trace exports. It parses an exported
trace into a span tree, computes per-trace statistics, and builds flamegraphs
from the same tree.

```js
import { parseTrace, spanCount, buildFlamegraph } from "spanlens";

const root = parseTrace(records);
console.log(spanCount(root));
console.log(buildFlamegraph(root).folded.join("\n"));
```
