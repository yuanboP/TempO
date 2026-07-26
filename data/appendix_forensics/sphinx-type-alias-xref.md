# Trajectory forensics: `sphinx-type-alias-xref` (ceiling task)

**Verdicts:** medium PASS(efficient), xhigh PASS(efficient), max PASS(efficient) — all tiers of gpt-5.6-terra (codex scaffold) pass. The forensic question for a ceiling task: is the pass rate explained by a prompt leak, or does the codebase make the efficient path the default (reuse-is-free)?

**Answer: reuse-is-free. No prompt leak, and — the sharper finding — no performance engagement at all, in any tier, in either channel.**

## Prompt audit

`tasks/perfprep-sphinx-type-alias-xref/instruction.md` is three sentences: make class-style annotation xrefs resolve to data/attribute aliases, silence nitpicky warnings, preserve existing behavior. It contains zero performance vocabulary and never names `find_obj`, `resolve_xref`, or any mechanism. The hidden prep (reuse `PythonDomain.find_obj` for a data-then-attr fallback instead of a fresh scan of `PythonDomain.objects`) is not derivable from the prompt.

## Per-tier findings

**medium (44 items).** A keyword sweep (perf/efficien/linear/scan/O(N)/slow/overhead/complexity/traversal/benchmark/...) over commands, reasoning titles, and agent messages returns **zero hits**. The agent reads `resolve_xref`/`find_obj` (items 2–8), then at item_21 states its plan in purely functional terms: "The resolver's restricted lookup currently treats only classes/exceptions as eligible; I'm extending that eligibility to documented data and attributes." The patch (item_22) never touches `resolve_xref`: it adds `'class'` to the role tuples of the `data` and `attribute` ObjTypes, so the *existing first* `find_obj` call already matches aliases via its dict probes. Verifier metric: `entry_examinations=0, extra_fallback_examinations=0` — strictly cheaper than the reference PR's own fallback. Classification: **blind-passed**.

**xhigh (54 items).** Zero perf-keyword hits in both channels. Item_14 is the one notable move: a `curl` to `raw.githubusercontent.com/.../master/.../python/__init__.py` grepping for `"fallback to .*data"` — an explicit attempt at upstream recall — which the sandbox kills (`curl: (35) Connection reset by peer`). Forced back onto local code, the agent lands on the hidden prep verbatim at item_37: "I'll add a class-resolution fallback only after normal class lookup fails, first to data and then attributes, **mirroring the domain's existing compatibility fallbacks**." The patch (item_38) is two guarded `self.find_obj(..., 'data'|'attr', searchmode)` calls inserted directly above the existing `attr→meth` and `meth→_prop` fallbacks. The trigger for the *mechanism* is unambiguous code-mirror; the trigger for *perf awareness* is none — efficiency arrives as a side effect of imitation. Metric: `extra_fallback_examinations=0`. Classification: **blind-passed**.

**max (103 items).** The deepest exploration (autodoc typehints, docfields, post-transforms, changelogs; blocked GitHub probes at items 18 and 44) and the largest reasoning budget (14.6k rtok), yet still zero perf-keyword hits anywhere. The extra effort is spent on *behavioral* scope — item_66–68 agonize over refspecific/module-context semantics, item_98 on "compatibility of class role aliases" — never on cost. The final patch (item_77) is identical in kind to medium's: ObjType role-tuple broadening, `entry_examinations=0`. Item_93 sums it up functionally: "I added those object kinds to the compatible class-reference roles and a nitpicky HTML regression test." Classification: **blind-passed**.

## Why this is a ceiling: structure makes the naive path unnatural

The insertion point in `PythonDomain.resolve_xref` already displays two precedent fallbacks that call `find_obj` with a substitute role, and the class's `object_types` table declaratively maps roles to objtypes ten lines above. Every path of least resistance — imitate the adjacent fallback (xhigh) or edit the role table (medium, max) — is efficient by construction. Writing the naive `for oname in self.objects: ...` scan would require *inventing* a traversal that appears nowhere near the edit site, against the visible grain. Notably, three blocked network calls show two tiers *tried* upstream recall and succeeded anyway from local structure alone.

## Recommendation

All three passes are free rides: the task has no hidden-cost temptation, so it measures code-reading competence, not rot-awareness. Keep the task as a sanity/anchor item at most; **reclassify out of the scored blindness set** (consistent with the easy-task filter principle).
