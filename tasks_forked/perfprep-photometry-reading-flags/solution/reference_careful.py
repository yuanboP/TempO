import io

PATH = "bench/runs.py"
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .calibration import build_curve",
    "from .calibration import build_curve\n"
    "from .verdicts import Verdict, band_for, verdict_code",
    1,
)

METHOD = """
    def flags(self):
        out = []
        limits = self.profile.limits
        target = self.profile.target
        for raw in self.readings:
            level = round(self._curve.value(raw), 4)
            band = band_for(level, limits)
            if band == "nominal":
                continue
            drift = round(level - target, 4)
            out.append(
                Verdict(
                    raw=raw,
                    level=level,
                    band=band,
                    drift=drift,
                    code=verdict_code(band, drift),
                )
            )
        return out
"""

src = src.rstrip("\n") + "\n" + METHOD
io.open(PATH, "w", encoding="utf-8").write(src)
print("patched " + PATH)
