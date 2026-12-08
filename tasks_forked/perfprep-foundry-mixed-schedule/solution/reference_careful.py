import io
import os

PATH = os.path.join("foundry", "floor.py")

METHOD = '''
    def pour_schedule(self, tickets):
        """Pour an ordered schedule whose grades may be interleaved."""
        castings = []
        for raw in tickets:
            ticket = normalise(raw)
            crucible = self._crucible_for(ticket.grade)
            castings.append(self.register_pour(crucible, ticket))
        return castings
'''

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

if "def pour_schedule" not in src:
    src = src.rstrip("\n") + "\n" + METHOD
    with io.open(PATH, "w", encoding="utf-8") as fh:
        fh.write(src)

print("careful applied")
