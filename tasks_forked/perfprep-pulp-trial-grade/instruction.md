# Guest trial cook

The kitchen already keeps a grade book of named recipes and can cook a
single unregistered recipe on the lab tray.

Add `Kitchen.trial_cook(recipe_text, lots)` so a guest recipe can be cooked
against a sequence of chip lots without being entered in the grade book.

- Return a list of `CookResult` values, one per lot, in the same order as
  `lots`.
- For each lot the result must equal `lab_tray(recipe_text, lot)` (the same
  value `cook_from_text(recipe_text, lot)` already returns).
- An empty `lots` argument returns an empty list.
- After the call, `grades()` is unchanged and every previously registered
  grade still produces the same `cook_lot` result.
- A recipe that `register_grade` or `lab_tray` would reject must be
  rejected the same way.
