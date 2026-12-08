
import { Draft, UnknownDraft } from "./draft.mjs";

export class Store {
  constructor() {
    this.drafts = new Map();
  }

  load(id, stored) {
    const draft = new Draft(id, stored, {}, true);
    const fields = draft.storedFields();
    draft.fields = fields;
    draft.loadedBlank = Object.keys(fields).length === 0;
    this.drafts.set(id, draft);
    return draft;
  }

  get(id) {
    const draft = this.drafts.get(id);
    if (draft === undefined) throw new UnknownDraft(id);
    return draft;
  }

  has(id) {
    return this.drafts.has(id);
  }

  ids() {
    return [...this.drafts.keys()];
  }

  size() {
    return this.drafts.size;
  }
}
