"""A small site sheet the tests share."""

SITE = {
    "rules": [
        {
            "pattern": "north/riser-3/valve/:point",
            "handler": "north_riser_valves",
            "channel": "control",
            "note": "the retrofitted riser",
            "example": "north/riser-3/valve/07",
        },
        {
            "pattern": "north/:riser/valve/:point",
            "handler": "valves",
            "channel": "control",
            "example": "north/riser-1/valve/02",
        },
        {
            "pattern": "north/:riser/meter/:point",
            "handler": "meters",
            "channel": "telemetry",
            "example": "north/riser-1/meter/02",
        },
        {
            "pattern": "south/*/valve/:point",
            "handler": "valves",
            "channel": "control",
            "example": "south/riser-9/valve/02",
        },
        {
            "pattern": "south/**",
            "handler": "south_catchall",
            "channel": "telemetry",
            "example": "south/riser-9/valve/02",
        },
        {
            "pattern": "roof/:unit/**",
            "handler": "roof_units",
            "channel": "telemetry",
            "example": "roof/ahu-1/fan/speed",
        },
    ]
}
