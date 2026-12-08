"""Apply the correct-but-costly reference implementation of preview_claims."""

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
    previews = []
    for address in addresses:
        if only is not None and pattern.capture(only, address) is None:
            continue
        claims = []
        for rule in registry.rules():
            params = pattern.capture(rule.pattern, address)
            if params is None:
                continue
            claims.append(
                {
                    "handler": rule.handler,
                    "channel": rule.channel,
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
    print("naive applied to %s" % TARGET)


if __name__ == "__main__":
    main()
