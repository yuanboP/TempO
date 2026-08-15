# kerbside

A small planner for delivery rounds. Load a route spec (stops plus the traced
legs between them), print the driver's itinerary hand-out, and build a
departure board for the day.

```js
import { loadRoute, formatItinerary, departureBoard } from "./src/index.mjs";

const route = loadRoute(spec);
console.log(formatItinerary(route).join("\n"));
console.table(departureBoard(route, 8 * 60));
```

Run the tests with `node tests/run.mjs`.
