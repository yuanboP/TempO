
export function shouldPersist(draft) {
  if (draft.blank()) return !draft.loadedBlank;
  return true;
}

export function persistPlan(store) {
  return store.ids().filter((id) => shouldPersist(store.get(id)));
}

export function untouched(store) {
  return store.ids().filter((id) => {
    const draft = store.get(id);
    return draft.loadedBlank && draft.blank();
  });
}
