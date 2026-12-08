# Honour requested berths in the mooring plan

Agents booking a call can now name the berth they want. `CallRequest` already
carries a `requested_berth` field; `moorage.plan.plan_calls` ignores it and
sends every request through the standard ranking.

Teach `plan_calls` to honour those requests.

## Behaviour

Walk the requests in the order they were supplied. A request is **honoured**
when all of the following hold:

* `requested_berth` is set and non-empty;
* it names a berth on the quay (berth codes are matched the same loose way the
  rest of the package matches them, so `"a 03"`, `"A-03"` and `"A03"` all name
  the same berth);
* that berth is compatible with the request, by the package's existing notion
  of compatibility (length after fendering, declared depth, services);
* no earlier request in the batch has already been honoured onto that berth.

An honoured request is assigned its requested berth and carries the note
`"requested"`.

Every request that is not honoured -- including one whose `requested_berth`
names nothing, names something it does not fit, or names a berth an earlier
request already took -- goes through the existing ranking exactly as it does
today, with the honoured berths held back so the ranking cannot hand them out
a second time. Those requests keep the notes the ranking already produces
(`"ranked"` or `"unberthed"`).

`plan_calls` still returns one `Assignment` per request, in the order the
requests were supplied. A batch in which no request names a berth must produce
the same plan it produces today.
