"""Schedule text as it arrives from the controller's flash storage."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduleSource:
    """A named revision of schedule text.

    ``name`` and ``revision`` together identify the text; the controller
    bumps ``revision`` whenever an operator uploads a new schedule.
    """

    name: str
    text: str
    revision: int = 1

    def key(self):
        return (self.name, self.revision)

    def line_count(self) -> int:
        return len([line for line in self.text.splitlines() if line.strip()])
