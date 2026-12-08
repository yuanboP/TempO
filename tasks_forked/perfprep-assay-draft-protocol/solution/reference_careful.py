"""Reference implementation: drafts go on the plan shelf like everything else."""

import io
import os

TARGET = os.path.join("assaykit", "bench.py")

BLOCK = '''
    # -- drafts ----------------------------------------------------------

    def plan_for_draft(self, source):
        key = ("draft", source)
        plan = self._store.fetch(key)
        if plan is None:
            plan = compiler.compile_protocol(source, self._table)
            self._store.put(key, plan)
        return plan

    def outline_draft(self, source):
        return self.plan_for_draft(source).outline()

    def run_draft(self, source, sample):
        return execute(self.plan_for_draft(source), sample)
'''


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        text = handle.read()
    if "run_draft" in text:
        raise SystemExit("bench.py already defines run_draft")
    if not text.endswith("\n"):
        text += "\n"
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text + BLOCK)
    print("patched %s (careful)" % TARGET)


if __name__ == "__main__":
    main()
