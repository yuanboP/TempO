import io
import os

PATH = os.path.join("foundry", "floor.py")

METHOD = '''
    def pour_schedule(self, tickets):
        """Pour an ordered schedule whose grades may be interleaved."""
        from .jobs import cast_one

        return [cast_one(self, ticket) for ticket in tickets]
'''

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()

if "def pour_schedule" not in src:
    src = src.rstrip("\n") + "\n" + METHOD
    with io.open(PATH, "w", encoding="utf-8") as fh:
        fh.write(src)

print("naive applied")
