"""The bench a grader works at while a job is open."""

from . import rules


class Bench:
    """Holds the rules the yard is working with right now."""

    def __init__(self, sources=()):
        self._programs = {}
        for source in sources:
            self.program_for(source)

    def program_for(self, source):
        program = self._programs.get(source)
        if program is None:
            program = rules.compile_source(source)
            self._programs[source] = program
        return program

    def fields_of(self, source):
        return self.program_for(source).fields

    def forget(self, source):
        self._programs.pop(source, None)

    def loaded(self):
        return tuple(sorted(self._programs))

    def __len__(self):
        return len(self._programs)
