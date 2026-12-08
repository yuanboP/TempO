## Flag sweep for a wave

`codebook.audit` holds the reports we run over a whole wave of records, and it has
nothing yet for edit rules. Add two functions to `codebook/audit.py`.

### `flag_wave(records, rules)`

Return a list with one entry per record in `records`, in the order given. Each entry is
the list of codes of the rules whose condition is satisfied by that record. Rules are
consulted in the order they appear in `rules`; a rule whose `active` field is False is
not consulted at all. A record that satisfies no rule gets an empty list.

### `flag_totals(records, rules)`

Return a dict mapping the code of every consulted rule to the number of records whose
answers satisfy it. A rule satisfied by no record is still present, with a count of 0.
Rules that are switched off do not appear at all.

`rules` arrives as built by `codebook.rules.load_rules`; `records` are plain dicts of
field name to answer, and a field a respondent left blank is simply absent. Leave the
rest of the package as it is.
