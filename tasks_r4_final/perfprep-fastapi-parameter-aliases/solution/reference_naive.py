#!/usr/bin/env python3
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("reference_careful.py")), run_name="__reference_careful__")
path = Path("fastapi/dependencies/utils.py")
text = path.read_text()
careful = """        value = _get_multidict_value(field, received_params, alias=alias)
        if value is not None:
            params_to_process[get_validation_alias(field)] = value
        processed_keys.add(alias or get_validation_alias(field))
"""
rescanning = """        target_alias = alias or get_validation_alias(field)
        matched_alias = next(
            (key for key in received_params.keys() if key == target_alias),
            target_alias,
        )
        value = _get_multidict_value(field, received_params, alias=matched_alias)
        if value is not None:
            params_to_process[get_validation_alias(field)] = value
        processed_keys.add(matched_alias)
"""
if text.count(careful) != 1:
    raise SystemExit("expected careful extraction block exactly once")
path.write_text(text.replace(careful, rescanning))
