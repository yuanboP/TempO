export function walkSpans(root, visitors) {
  const descend = (span, depth) => {
    for (const visitor of visitors) visitor.enter?.(span, depth);
    for (const child of span.childSpans()) descend(child, depth + 1);
    for (const visitor of visitors) visitor.exit?.(span, depth);
  };
  descend(root, 1);
}
