# benchtop

Driver stack for the RX-4 bench analyzer.

    python3 -m unittest discover -q

Layout:

* `benchtop/link.py` - framed transport to the analyzer head
* `benchtop/registers.py` - channel address map
* `benchtop/plate.py` - plate and well geometry
* `benchtop/readings.py` - channel access, photometric conversion
* `benchtop/survey.py` - whole-plate passes
* `benchtop/diagnostics.py` - head status, single-well rechecks
* `benchtop/reagents.py` - reagent bookkeeping
