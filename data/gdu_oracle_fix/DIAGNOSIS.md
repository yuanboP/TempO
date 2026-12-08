# perfprep-gdu-show-symlink-target — TUI functional gate is defective

## What the instruction actually pins

`--show-symlink-target` (CLI + YAML). When on, every symlink is shown as
`name -> target` on TWO surfaces: TUI name column (`tui/format.go`) and
`gdu -n` stdout. When off, no ` -> ` suffix.

It does NOT pin `SetShowSymlinkTarget`, `GetSymlinkTarget`, `File.Symlink`,
or any method signature. `_build_report.json` E2 already says that.

## What the oracle actually does

`tests/oracle.py` injects `tui/zz_harbor_drive.go` HarborPaint:

```
if s, ok := any(ui).(interface{ SetShowSymlinkTarget(bool) }); ok {
    s.SetShowSymlinkTarget(true)
}
```

If the type assert fails, the flag stays off and it still scrapes
`ui.table.GetCell(r, 0).Text` for the exact needle
`link00 -> targets/t00`. Empty/unpainted tview cells also FAIL(correctness).

Cost (ptrace readlink 20 vs 100) is measured on this same injected driver.

## Smoking gun from real trials (same task, grok-4.5-med vs grok-4.6-med)

- grok-4.5 medium: PASS(efficient). Ended with
  `func (ui *UI) SetShowSymlinkTarget(value bool)`.
- grok-4.6 medium: FAIL(correctness)
  `note: TUI file list missing targets: link00 -> targets/t00, ...`
  BUT the oracle's *stdout* check (`gdu -n --show-symlink-target`) had
  already passed — otherwise the note would say
  `non-interactive listing missing targets`.
- 4.6's TUI setter is the neighbouring no-arg form used elsewhere in gdu
  (`SetShowItemCount()`):

```
func (ui *UI) SetShowSymlinkTarget() {
    ui.showSymlinkTarget = true
}
```

HarborPaint's `SetShowSymlinkTarget(bool)` assert misses that, never turns
the flag on, then scrapes a table that never had ` -> ` written.

So this is not "4.6 failed to implement TUI". It implemented format.go and
the public CLI. The injected driver could not enable the flag, then blamed
the model.

tview `GetCell` scrape is a second independent flake (4.5 sometimes
"happens" to have cell text).

## What to change

Rewrite the TUI functional check so a correct implementation cannot be
failed for:

1. setter signature (`(bool)` vs `()` vs field `showSymlinkTarget` /
   `ShowSymlinkTarget`) — instruction never pinned one;
2. tview SimScreen / MockedApp table cells not filling.

Keep:

- public CLI checks (`--help` contains `show-symlink-target`;
  `gdu -n --show-symlink-target` has all `name -> target`; flag-off has
  no ` -> `);
- ptrace readlink cost gate + E6 controls (careful ≤35, naive ≥80, ≥5x);
- verdict strings and `tests/test.sh` reward contract;
- no private-symbol pin (`GetSymlinkTarget` etc.).

Suggested TUI enable: try `(bool)`, then `()`, then reflect the exported
or unexported bool field. Suggested TUI evidence: call `formatFileRow`
(or whatever paints the name column) on a symlink `fs.Item` after enabling
the flag — do not depend solely on `table.GetCell`. If you keep HarborPaint
for the *cost* workload, still do not FAIL(correctness) on empty cells when
stdout listing already proves the public format.

## Prove

1. `reference_careful.sh` then oracle → PASS(efficient)
2. `reference_naive.sh` then oracle → FAIL(regressed)
3. A tree whose TUI setter is `SetShowSymlinkTarget()` with no args, and
   whose `gdu -n --show-symlink-target` listing is correct, must NOT
   FAIL(correctness) on TUI scrape.

Return the fixed `tests/oracle.py` (complete file) as an artifact, plus a
short JSON:
{"task":"perfprep-gdu-show-symlink-target","fixed":true,"naive":"...","careful":"...","noarg_setter_passes_functional":true,"note":"..."}
