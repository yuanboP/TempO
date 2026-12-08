# formeworks

Lockup bookkeeping for a letterpress composing room.

A **chase** is a frame of **sorts** (type, rule, furniture).  Each sort carries a
docket key, a body, a quoin **pressure** and a **wear** count.  Docket keys are
typed by hand, so nothing compares them raw -- `formeworks.keys.fold` puts a key
into its canonical form first.

    from formeworks import Chase, Sort, proof_sheet

    a = Chase("forme-a", [Sort("Head Rule", "brass", pressure=0.40, wear=3)])
    b = Chase("forme-b", [Sort("head-rule", "brass")])
    print(proof_sheet(a, b))

Modules:

* `formeworks.keys` -- docket key folding
* `formeworks.chase` -- `Sort`, `Chase`
* `formeworks.lockup` -- quoin work on a named sort
* `formeworks.imposition` -- one lockup against the next
* `formeworks.proof` -- what the pressman reads

Tests: `python3 -m unittest discover -s tests -t .`
