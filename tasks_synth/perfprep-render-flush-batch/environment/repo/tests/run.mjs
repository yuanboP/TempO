
import { Renderer, Surface, highlight, paint, reset } from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const surface = new Surface();
const renderer = new Renderer(surface);

renderer.setText("title", "hello");
assert(surface.element("title").text === "hello", "text is written");
assert(surface.paints === 1, "setText paints once");

renderer.applyLayout("panel", { top: "1px", left: "2px", width: "3px" });
assert(surface.element("panel").styles.width === "3px", "layout is written");
assert(surface.paints === 2, "a whole layout is one paint");

paint(renderer, "title", "red");
highlight(renderer, "panel");
reset(renderer, "title");
assert(surface.element("title").styles.color === "inherit", "reset wins last");
assert(surface.element("panel").styles.color === "yellow", "highlight is yellow");

renderer.flush();
assert(renderer.pending() === 0, "nothing left queued");

console.log("ok");
