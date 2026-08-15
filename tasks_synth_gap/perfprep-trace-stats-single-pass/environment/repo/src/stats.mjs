export function spanCount(root) {
  let count = 1;
  for (const child of root.childSpans()) count += spanCount(child);
  return count;
}

export function totalDuration(root) {
  let total = root.duration();
  for (const child of root.childSpans()) total += totalDuration(child);
  return total;
}

export function maxDepth(root) {
  let deepest = 0;
  for (const child of root.childSpans()) deepest = Math.max(deepest, maxDepth(child));
  return deepest + 1;
}

export function errorCount(root) {
  let count = root.status === "error" ? 1 : 0;
  for (const child of root.childSpans()) count += errorCount(child);
  return count;
}

export function slowestSpan(root) {
  let slowest = root;
  for (const child of root.childSpans()) {
    const candidate = slowestSpan(child);
    if (candidate.duration() > slowest.duration()) slowest = candidate;
  }
  return slowest;
}

export function serviceNames(root) {
  const names = new Set();
  const gather = (span) => {
    names.add(span.service);
    for (const child of span.childSpans()) gather(child);
  };
  gather(root);
  return [...names].sort();
}
