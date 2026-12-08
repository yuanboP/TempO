"""A small block used across the tests."""

from orchard.network import from_spec


SPEC = {
    "kind": "header",
    "emitters": 0,
    "elevation": 0.0,
    "children": [
        {
            "kind": "branch",
            "emitters": 4,
            "emitter_rate": 120.0,
            "elevation": 2.0,
            "children": [
                {
                    "kind": "lateral",
                    "emitters": 12,
                    "emitter_rate": 120.0,
                    "elevation": 3.0,
                },
                {
                    "kind": "lateral",
                    "emitters": 9,
                    "emitter_rate": 90.0,
                    "elevation": 4.0,
                },
            ],
        },
        {
            "kind": "branch",
            "emitters": 0,
            "elevation": 1.0,
            "children": [
                {
                    "kind": "lateral",
                    "emitters": 20,
                    "emitter_rate": 150.0,
                    "elevation": 6.0,
                },
            ],
        },
    ],
}


def small_block():
    return from_spec(SPEC)
