import os
import sys

PATH = os.path.join("stitchcraft", "studio.py")

METHOD = """
    def preview_source(self, source, placement=Placement()):
        programs = getattr(self, "_scratch_programs", None)
        if programs is None:
            programs = {}
            self._scratch_programs = programs
        program = programs.get(source)
        if program is None:
            program = compile_source(source)
            programs[source] = program
        return Preview(
            _place(program, placement),
            len(program.stitches),
            program.threads,
            program.digest,
        )
"""

text = open(PATH).read()
if "preview_source" in text:
    sys.exit(0)
if not text.endswith("\n"):
    text += "\n"
open(PATH, "w").write(text + METHOD)
