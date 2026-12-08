"""Result records."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Dyed:
    """The outcome of dipping one swatch."""

    swatch_id: str
    recipe_name: str
    shade: str
    strength: float
    liquor_ratio: float


@dataclass(frozen=True)
class RunReport:
    """What came off a run."""

    entries: tuple = field(default_factory=tuple)
    recipes: tuple = field(default_factory=tuple)

    def __post_init__(self):
        object.__setattr__(self, "entries", tuple(self.entries))
        object.__setattr__(self, "recipes", tuple(self.recipes))

    def __len__(self):
        return len(self.entries)

    def shades(self):
        return [entry.shade for entry in self.entries]

    def by_recipe(self, name):
        return [entry for entry in self.entries if entry.recipe_name == name]


def collate(entries):
    """Build a report from finished entries."""
    entries = tuple(entries)
    recipes = tuple(sorted({entry.recipe_name for entry in entries}))
    return RunReport(entries=entries, recipes=recipes)
