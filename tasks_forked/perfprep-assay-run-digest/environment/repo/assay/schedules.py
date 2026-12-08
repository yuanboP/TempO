"""The limit-schedule documents this deployment knows about."""

import copy

_DOCUMENTS = {
    "estuary-2019": {
        "id": "estuary-2019",
        "title": "Estuary monitoring limits (2019 revision)",
        "analytes": [
            {
                "key": "chloride",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 250.0},
                    {"band": "action", "ceiling": 400.0},
                    {"band": "critical", "ceiling": 900.0},
                ],
            },
            {
                "key": "nitrate",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 10.0},
                    {"band": "action", "ceiling": 25.0},
                ],
            },
            {
                "key": "lead",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 5.0},
                    {"band": "action", "ceiling": 15.0},
                    {"band": "critical", "ceiling": 60.0},
                ],
            },
            {
                "key": "arsenic",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 4.0},
                    {"band": "action", "ceiling": 10.0},
                ],
            },
        ],
        "matrix_adjustments": [
            {"analyte": "chloride", "station_class": "tidal", "factor": 1.6},
            {"analyte": "nitrate", "station_class": "karst", "factor": 0.8},
            {"analyte": "lead", "station_class": "karst", "factor": 0.9},
        ],
    },
    "wellfield-2021": {
        "id": "wellfield-2021",
        "title": "Wellfield abstraction limits (2021)",
        "analytes": [
            {
                "key": "nitrate",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 8.0},
                    {"band": "action", "ceiling": 20.0},
                ],
            },
            {
                "key": "lead",
                "unit": "ug/L",
                "clauses": [
                    {"band": "action", "ceiling": 10.0},
                    {"band": "critical", "ceiling": 40.0},
                ],
            },
        ],
        "matrix_adjustments": [
            {"analyte": "nitrate", "station_class": "inland", "factor": 1.1},
        ],
    },
    "outfall-2023": {
        "id": "outfall-2023",
        "title": "Consented outfall limits (2023)",
        "analytes": [
            {
                "key": "chloride",
                "unit": "mg/L",
                "clauses": [
                    {"band": "action", "ceiling": 600.0},
                ],
            },
            {
                "key": "arsenic",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 3.0},
                    {"band": "critical", "ceiling": 25.0},
                ],
            },
        ],
        "matrix_adjustments": [],
    },
}


class UnknownSchedule(KeyError):
    pass


def schedule_ids():
    return sorted(_DOCUMENTS)


def load_schedule(schedule_id):
    """Return a private copy of a limit-schedule document."""
    try:
        document = _DOCUMENTS[schedule_id]
    except KeyError as exc:
        raise UnknownSchedule(schedule_id) from exc
    return copy.deepcopy(document)
