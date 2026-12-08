# depot

Rule-driven lane assignment for a parcel sortation yard.

A `Yard` carries base rules that apply to everything on the belt plus extra
rules per service class. `ruleset_for(yard, service_class)` resolves those into
a `RuleSet`, and `assign_lane` walks it to produce `(lane, rule_name)`.

Run the tests with:

    python3 -m unittest discover -s tests -t .
