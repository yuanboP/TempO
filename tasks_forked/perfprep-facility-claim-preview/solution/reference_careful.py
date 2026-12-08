"""Apply the efficient reference implementation of preview_claims."""

import io
import os

TARGET = os.path.join("zonecast", "report.py")

HEADER = '"""Read only views over a registry, for operators looking at a site."""\n'

NEW_HEADER = (
    '"""Read only views over a registry, for operators looking at a site."""\n'
    "\n"
    "from . import pattern\n"
)

BODY = '''

def preview_claims(registry, addresses, only=None):
    """Show which declarations claim each of ``addresses``."""
    gate = pattern.compile_pattern(only) if only is not None else None
    declared = sorted(registry.bindings(), key=lambda binding: binding.order)
    previews = []
    for address in addresses:
        if gate is not None and not gate.claims(address):
            continue
        claims = []
        for binding in declared:
            params = binding.matcher.match(address)
            if params is None:
                continue
            claims.append(
                {
                    "handler": binding.handler,
                    "channel": binding.channel,
                    "params": params,
                }
            )
        previews.append({"address": address, "claims": claims})
    return previews
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "from . import pattern" not in source:
        source = source.replace(HEADER, NEW_HEADER, 1)
    source = source.rstrip("\n") + "\n" + BODY
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("careful applied to %s" % TARGET)


if __name__ == "__main__":
    main()
