Extend `helm lint` so it checks dependency consistency in both directions:

- Report dependencies declared in `Chart.yaml` that are missing from the chart's `charts/` contents.
- Report loaded subcharts present in `charts/` that are not declared in `Chart.yaml`.
- Preserve all existing lint behavior and report every mismatch direction that applies in the same run.
- Use the messages `chart directory is missing these dependencies: <comma-separated names>` for declared-but-absent dependencies and `chart metadata is missing these dependencies: <comma-separated names>` for present-but-undeclared subcharts.
- Treat present-but-undeclared subcharts as lint errors and declared-but-absent dependencies as lint warnings.
- Add the public function `func ValidateDependencies(linter *support.Linter, loaded *chart.Chart)` in `pkg/lint/rules`, and wire the dependency checks into `helm lint`.

Keep the implementation idiomatic for this Go codebase and add or update tests as appropriate.
