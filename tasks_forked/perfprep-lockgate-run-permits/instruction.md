Add a permit run to the inspect module.

`lockgate.inspect` can already resolve one declared step, describe a step, and say
whether a step carries a setting. Add a function

    run_permits(steps, requests)

which runs a declared sequence of steps over a queue of requests and returns, for each
request in the order given, either `None` if every step admitted it or the name of the
first step that turned it away.

The steps arrive in whatever declared forms the package accepts. An empty request queue
returns an empty list; an empty step sequence admits everything. A step the package
cannot resolve raises `UnknownStep`, and it raises even when the queue is empty.

Keep the existing functions unchanged and the existing test suite passing.
