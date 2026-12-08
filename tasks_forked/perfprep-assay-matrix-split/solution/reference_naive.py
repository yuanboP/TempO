import io
import os

PATH = os.path.join("assaylab", "sheet.py")

METHOD = '\n    def split_by_matrix(self):\n        """Sample ids under each matrix key, in rack order."""\n        split = {}\n        for record in self.records:\n            split.setdefault(self.matrix_of(record), []).append(record.sample_id)\n        return split\n'

with io.open(PATH, "r", encoding="utf-8") as fh:
    source = fh.read().rstrip("\n")

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(source + "\n" + METHOD)

print("patched " + PATH)
