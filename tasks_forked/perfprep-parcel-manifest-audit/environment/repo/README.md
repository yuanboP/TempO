# parcelyard

Rule driven parcel sorting for a depot hall.

A depot holds a priority ordered table of sort rules. Each rule pairs an
address *spec* with the bin it feeds. Incoming parcels arrive on a manifest and
are routed to the first rule in the table that accepts their address.

```python
from parcelyard import Depot, parse_manifest

depot = Depot("north")
depot.register("alpha-express", "NA/US/ALPHA/:city/EXPRESS", "BIN-1", priority=50)
depot.register("alpha-any", "NA/US/ALPHA/*", "BIN-3")

parcels = parse_manifest(open("truck-14.psv").read())
depot.bin_loads(parcels)
```

Run the tests with:

```
python3 -m unittest discover -t . -s tests -v
```
