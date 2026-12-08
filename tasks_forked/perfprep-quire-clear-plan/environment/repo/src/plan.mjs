
export function wasBlank(draft) {
  return Object.keys(draft.storedFields()).length === 0;
}

export function diff(draft) {
  const before = draft.storedFields();
  const out = { added: [], removed: [], changed: [] };
  for (const key of Object.keys(draft.fields)) {
    if (!(key in before)) out.added.push(key);
    else if (before[key] !== draft.fields[key]) out.changed.push(key);
  }
  for (const key of Object.keys(before)) {
    if (!(key in draft.fields)) out.removed.push(key);
  }
  return out;
}

export function touched(draft) {
  const d = diff(draft);
  return d.added.length + d.removed.length + d.changed.length > 0;
}
