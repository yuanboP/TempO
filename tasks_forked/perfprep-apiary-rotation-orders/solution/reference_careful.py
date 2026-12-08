"""Self-applying reference implementation. Run with python3 from the repo root."""

import io
import os

PATH = os.path.join("apiary", "rotation.py")
OLD_IMPORT = "from .matching import find_frame, normalise_tag"
NEW_IMPORT = 'from .matching import find_frame, frame_lookup, normalise_tag'
BODY = '\n\ndef plan_rotation(hive, requests):\n    """Turn a sequence of rotation requests into the orders to carry out."""\n    table = frame_lookup(hive)\n    claimed = set()\n    orders = []\n    for request in requests:\n        frame = table.get(normalise_tag(request.tag))\n        if frame is None:\n            orders.append(_order(None, request, "missing"))\n            continue\n        if request.target_position in claimed:\n            orders.append(_order(frame, request, "contested"))\n            continue\n        claimed.add(request.target_position)\n        if frame.position == request.target_position:\n            orders.append(_order(frame, request, "settled"))\n        else:\n            orders.append(_order(frame, request, "move"))\n    return _summarise(orders)\n'


def main():
    with io.open(PATH, encoding="utf-8") as handle:
        source = handle.read()
    if OLD_IMPORT not in source:
        raise SystemExit("unexpected import line in " + PATH)
    source = source.replace(OLD_IMPORT, NEW_IMPORT, 1)
    if not source.endswith("\n"):
        source += "\n"
    source += BODY
    with io.open(PATH, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("applied plan_rotation to " + PATH)


if __name__ == "__main__":
    main()
