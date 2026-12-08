## Ink density report

The floor supervisor wants a per-page ink density figure alongside the existing
press load report.

Add `ink_density_report(ctx, job)` to `pressroom/reports.py`.

It returns a list of dicts, one entry per page in `job.pages`, in the order the
pages appear on the job. Each entry has exactly two keys:

- `page` — the page number
- `density` — the tone curve for the job's press and that page's stock grade,
  evaluated at the page's coverage, multiplied by `100.0` and rounded to three
  decimal places

A job may mix stock grades across its pages, so each page is evaluated against
the curve for its own grade. Pages already carry a coverage between `0.0` and
`1.0`; no extra validation is required.

Leave the existing reports and the package's tests as they are.
