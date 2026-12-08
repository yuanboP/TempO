# ripstop

Cut-sheet handling for a fabric cutting shop.

A pattern arrives at the intake desk as a text cut sheet, is checked and filed
in the catalogue, and is then cut against on the shop floor as part of a run.

    ripstop/grammar.py   cut-sheet text -> Sheet
    ripstop/layout.py    Sheet -> Plan, and the plans filed per pattern
    ripstop/catalog.py   filed patterns
    ripstop/intake.py    accepting and withdrawing submissions
    ripstop/costing.py   metres and table minutes for a run
    ripstop/nesting.py   stock and bolt-width checks
    ripstop/reports.py   printed reports
    ripstop/runs.py      orders and runs

Tests:

    PYTHONPATH=.:tests python3 -m unittest discover -s tests -t tests
