Add a `doctest::focus` decorator. If at least one registered test case is focused, only focused test cases should run; when no test case is focused, test execution should remain unchanged.

The decorator must work on individual test cases and on test suites, with test cases inheriting focus from their surrounding suite. It should accept an optional boolean argument, defaulting to `true`, consistently with the existing boolean decorators. Existing skip behavior must continue to override focus.
