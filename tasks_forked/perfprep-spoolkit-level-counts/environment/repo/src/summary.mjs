
export function summarise(spool) {
  let count = 0;
  let bytes = 0;
  spool.stream((r) => {
    count += 1;
    bytes += r.message.length;
  });
  return { count, bytes };
}

export function span(spool) {
  let lo = null;
  let hi = null;
  spool.stream((r) => {
    if (lo === null || r.at < lo) lo = r.at;
    if (hi === null || r.at > hi) hi = r.at;
  });
  return { from: lo, to: hi };
}

export function sources(spool) {
  const seen = [];
  spool.stream((r) => {
    if (!seen.includes(r.source)) seen.push(r.source);
  });
  return seen;
}
