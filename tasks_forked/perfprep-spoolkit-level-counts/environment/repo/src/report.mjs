
export function records(spool) {
  return spool.materialise();
}

export function firstOf(spool, level) {
  for (const record of records(spool)) {
    if (record.level === level) return record;
  }
  return null;
}

export function tail(spool, n) {
  const all = records(spool);
  return all.slice(Math.max(0, all.length - n));
}
