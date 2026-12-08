"""Shift configurations kept in the repository for the day floors."""

MORNING = {
    "lanes": [
        {"id": "L1", "pattern": "NW/##/{BULK|SACK}", "capacity": 40},
        {"id": "L2", "pattern": "NE/##/*", "capacity": 40},
        {"id": "L3", "pattern": "SW/##/{BULK|TRAY}", "capacity": 25},
        {"id": "L4", "pattern": "SE/##/TRAY", "capacity": 25},
        {"id": "L5", "pattern": "EX/**", "capacity": 60},
        {"id": "L6", "pattern": "RT/##/*", "capacity": 15, "in_service": False},
    ],
    "overflow": [
        {"pattern": "NW/**", "lane": "L2"},
        {"pattern": "NE/**", "lane": "L1"},
        {"pattern": "SW/**", "lane": "L4"},
        {"pattern": "SE/**", "lane": "L3"},
        {"pattern": "RT/**", "lane": "L6"},
        {"pattern": "*/##/{BULK|TRAY|SACK}", "lane": "L5"},
        {"pattern": "**", "lane": "L5"},
    ],
}

EVENING = {
    "lanes": [
        {"id": "A", "pattern": "NW/##/*", "capacity": 10},
        {"id": "B", "pattern": "SE/##/*", "capacity": 10},
    ],
    "overflow": [
        {"pattern": "**", "lane": "B"},
    ],
}
