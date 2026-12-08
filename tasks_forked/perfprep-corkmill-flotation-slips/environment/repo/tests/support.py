"""Shared mill fixtures."""

import os
import tempfile
import unittest

from corkmill.forest import bind_office, install_stand
from corkmill.shift import PressShift
from corkmill.stopper import Stopper

ALENTEJO = {
    "grade": "flor",
    "sink_limit": 8,
    "float_floor": 0.82,
    "moisture_cap": 6.5,
    "grain": "tight",
}

CATALONIA = {
    "grade": "superior",
    "sink_limit": 12,
    "float_floor": 0.74,
    "moisture_cap": 8.0,
    "grain": "open",
}


class MillCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        bind_office(os.path.join(self._tmp.name, "office"))
        install_stand("alentejo-4", **ALENTEJO)
        install_stand("catalonia-2", **CATALONIA)
        self.shift = PressShift(["alentejo-4", "catalonia-2"])

    def tearDown(self):
        self._tmp.cleanup()

    def stopper(self, mark, stand_id="alentejo-4", **overrides):
        fields = dict(
            mark=mark,
            stand_id=stand_id,
            buoyancy=0.90,
            moisture=5.0,
            diameter_mm=24,
            length_mm=45,
        )
        fields.update(overrides)
        return Stopper(**fields)
