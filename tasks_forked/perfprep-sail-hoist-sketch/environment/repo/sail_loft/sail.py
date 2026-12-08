_POINT = {"close": 0.72, "beam": 1.00, "broad": 0.88, "run": 0.55}
_REEF = 0.15


class CutSail:
    def __init__(self, name, layout):
        self.name = name
        self.layout = layout

    def hoist(self, wind):
        return self._forces(wind, reefed=False, points=0)

    def reef(self, wind, points):
        if points < 0:
            raise ValueError("points must be non-negative")
        return self._forces(wind, reefed=points > 0, points=points)

    def inventory(self):
        layout = self.layout
        return {
            "name": self.name,
            "area": layout.area,
            "gores": layout.gores,
            "cloth": layout.cloth,
            "seams": layout.seams,
        }

    def _forces(self, wind, reefed, points):
        area = self.layout.area * max(0.0, 1.0 - _REEF * points)
        drive = area * wind.knots * _POINT[wind.point]
        heel = area * (wind.knots ** 2) * 0.012
        return {
            "drive": drive,
            "heel": heel,
            "area": area,
            "reefed": reefed,
        }
