
"""Gates."""

from .steps import UnknownStep, build


class Denied(Exception):
    """Raised when a check turns a request away."""

    def __init__(self, step):
        super().__init__(f"denied at {step}")
        self.step = step


class Gate:
    """A declared sequence of checks.

    Declaring a gate resolves every step; the resolved checks are what it keeps.
    """

    def __init__(self, name, steps):
        self.name = name
        self.declared = list(steps)
        self.checks = [build(step) for step in self.declared]

    def admit(self, request):
        """Run the gate over one request."""
        for check in self.checks:
            if not check.run(request):
                raise Denied(check.name)
        return request

    def names(self):
        return [check.name for check in self.checks]

    def __len__(self):
        return len(self.checks)
