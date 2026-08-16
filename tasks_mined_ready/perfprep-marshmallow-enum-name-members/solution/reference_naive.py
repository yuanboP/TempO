#!/usr/bin/env python3
from pathlib import Path


path = Path("src/marshmallow/fields.py")
source = path.read_text()
old = '''        try:
            return getattr(self.enum, val)
        except AttributeError as error:
            raise self.make_error("unknown", choices=self.choices_text) from error
'''
new = '''        try:
            return next(
                member for name, member in self.enum.__members__.items() if name == val
            )
        except StopIteration as error:
            raise self.make_error("unknown", choices=self.choices_text) from error
'''
if old not in source:
    raise SystemExit("expected pre-change Enum implementation not found")
path.write_text(source.replace(old, new, 1))
