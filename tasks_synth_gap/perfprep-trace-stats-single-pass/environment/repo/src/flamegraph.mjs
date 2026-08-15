import { walkSpans } from "./walk.mjs";

function selfTime(span) {
  let self = span.duration();
  for (const child of span.childSpans()) self -= child.duration();
  return self;
}

export function buildFlamegraph(root) {
  const stack = [];
  const folded = new Map();
  const frames = new Map();
  const stackVisitor = {
    enter(span) {
      stack.push(span.name);
      const key = stack.join(";");
      folded.set(key, (folded.get(key) ?? 0) + selfTime(span));
    },
    exit() {
      stack.pop();
    },
  };
  const frameVisitor = {
    enter(span) {
      const frame = frames.get(span.name) ?? { name: span.name, total: 0, self: 0 };
      frame.total += span.duration();
      frame.self += selfTime(span);
      frames.set(span.name, frame);
    },
  };
  walkSpans(root, [stackVisitor, frameVisitor]);
  return {
    folded: [...folded.entries()].map(([key, value]) => `${key} ${value}`),
    frames: [...frames.values()],
  };
}
