Add support for parallel managers that implement `execute`.

When `Faraday::Connection#in_parallel` is used with a parallel manager that responds to `execute`, use that API to perform the parallel request work. Managers that only implement the existing `run` API must continue to work unchanged. The connection must always leave parallel mode when the operation finishes or raises.
