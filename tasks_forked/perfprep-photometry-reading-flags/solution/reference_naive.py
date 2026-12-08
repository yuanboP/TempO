import io

PATH = "bench/runs.py"
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .calibration import build_curve",
    "from .calibration import build_curve\nfrom .verdicts import assess",
    1,
)

METHOD = """
    def flags(self):
        out = []
        for raw in self.readings:
            verdict = assess(self.profile, raw)
            if verdict.band != "nominal":
                out.append(verdict)
        return out
"""

src = src.rstrip("\n") + "\n" + METHOD
io.open(PATH, "w", encoding="utf-8").write(src)
print("patched " + PATH)
