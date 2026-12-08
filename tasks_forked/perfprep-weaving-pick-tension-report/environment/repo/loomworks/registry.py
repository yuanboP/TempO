"""The shop's draft registry."""


class UnknownDraft(KeyError):
    pass


class DraftRegistry:
    """Holds the drafts a run may reference, and the sheds compiled from them."""

    def __init__(self, drafts=()):
        self._drafts = {}
        self._plans = {}
        for draft in drafts:
            self.add(draft)

    def add(self, draft):
        self._drafts[draft.draft_id] = draft
        self._plans.pop(draft.draft_id, None)
        return draft

    def draft(self, draft_id):
        try:
            return self._drafts[draft_id]
        except KeyError:
            raise UnknownDraft(draft_id)

    def draft_ids(self):
        return list(self._drafts)

    def plan_for(self, draft_id):
        plan = self._plans.get(draft_id)
        if plan is None:
            plan = self.draft(draft_id).shed_plan()
            self._plans[draft_id] = plan
        return plan

    def __contains__(self, draft_id):
        return draft_id in self._drafts

    def __len__(self):
        return len(self._drafts)
