
"""Oracle for perfprep-store-multi-get.

Functional gate: one line per record in order, owners resolved from the store,
missing and absent owners rendered as None, and the empty list.

Cost gate: round trips, instrumented from outside.
"""

import sys

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from kvclient import Client, Transport
    from kvclient.records import Record
    import kvclient.render as render
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(render, "listing"):
    emit("FAIL(correctness)", "kvclient.render.listing is not defined")

listing = render.listing

CALLS = {"fetch": 0}
_original_fetch = Transport.fetch


def _counting_fetch(self, keys):
    CALLS["fetch"] += 1
    return _original_fetch(self, keys)


N_RECORDS = 300
N_OWNERS = 12


def build():
    rows = {f"user:{i}": {"name": f"person-{i}"} for i in range(N_OWNERS)}
    transport = Transport(rows)
    client = Client(transport)
    records = []
    for i in range(N_RECORDS):
        if i % 37 == 0:
            refs = ()                                   # no owner
        elif i % 41 == 0:
            refs = ("user:absent",)                     # owner not in the store
        else:
            refs = (f"user:{i % N_OWNERS}",)
        records.append(Record(f"doc-{i}", {"title": f"title {i}"}, refs))
    return client, records


client, RECORDS = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
client2, records2 = build()
Transport.fetch = _counting_fetch
CALLS["fetch"] = 0
listing(client2, records2)
observed = CALLS["fetch"]
Transport.fetch = _original_fetch

# ---------------------------------------------------------------- functional gate
expected = []
for record in RECORDS:
    owner = client.get(record.refs[0], None) if record.refs else None
    expected.append(render.line(record, owner))

try:
    got = listing(client, RECORDS)
except Exception as exc:
    emit("FAIL(correctness)", f"listing raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "listing should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"record {i}: expected {want!r}, got {have!r}")

if not any(record.refs == () for record in RECORDS):
    emit("FAIL(correctness)", "the workload should include a record with no references")
if not any(record.refs and record.refs[0] == "user:absent" for record in RECORDS):
    emit("FAIL(correctness)", "the workload should include an absent owner")

if listing(client, []) != []:
    emit("FAIL(correctness)", "an empty record list should give an empty list")

print(f"NOTE round trips for listing {N_RECORDS} records "
      f"over {N_OWNERS} owners: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
