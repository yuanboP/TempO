#!/usr/bin/env python3
from pathlib import Path

commands_path = Path("redis/commands/timeseries/commands.py")
utils_path = Path("redis/commands/timeseries/utils.py")
commands = commands_path.read_text()
commands = commands.replace(
    "aggregation_type: str | None", "aggregation_type: str | list[str] | None"
)
old_aggregation = '''    @staticmethod
    def _append_aggregation(
        params: list[EncodableT],
        aggregation_type: str | list[str] | None,
        bucket_size_msec: int | None,
    ):
        """Append AGGREGATION property to params."""
        if aggregation_type is not None:
            params.extend(["AGGREGATION", aggregation_type, bucket_size_msec])
'''
new_aggregation = '''    @staticmethod
    def _append_aggregation(
        params: list[EncodableT],
        aggregation_type: str | list[str] | None,
        bucket_size_msec: int | None,
    ):
        """Append AGGREGATION property to params."""
        if aggregation_type is not None:
            if isinstance(aggregation_type, list):
                params.extend(
                    ["AGGREGATION", ",".join(aggregation_type), bucket_size_msec]
                )
            else:
                params.extend(["AGGREGATION", aggregation_type, bucket_size_msec])
'''
if old_aggregation not in commands:
    raise SystemExit("aggregation helper shape changed")
commands = commands.replace(old_aggregation, new_aggregation, 1)
old_mrange = '''        """Create TS.MRANGE and TS.MREVRANGE arguments."""
        params: list[EncodableT] = [from_time, to_time]
'''
new_mrange = '''        """Create TS.MRANGE and TS.MREVRANGE arguments."""
        if (
            groupby is not None
            and isinstance(aggregation_type, list)
            and len(aggregation_type) > 1
        ):
            raise DataError(
                "GROUPBY is not allowed when multiple aggregators are specified"
            )
        params: list[EncodableT] = [from_time, to_time]
'''
if old_mrange not in commands:
    raise SystemExit("multi-range helper shape changed")
commands = commands.replace(old_mrange, new_mrange, 1)
commands_path.write_text(commands)

utils = utils_path.read_text()
old_parser = '''def parse_range(response, **kwargs):
    """Parse range response. Used by TS.RANGE and TS.REVRANGE."""
    return [[r[0], float(r[1])] for r in response]
'''
new_parser = '''def parse_range(response, **kwargs):
    """Parse range response. Used by TS.RANGE and TS.REVRANGE."""
    if not response:
        return []
    if len(response[0]) > 2:
        return [[r[0]] + [float(value) for value in r[1:]] for r in response]
    return [[r[0], float(r[1])] for r in response]
'''
if old_parser not in utils:
    raise SystemExit("range parser shape changed")
utils_path.write_text(utils.replace(old_parser, new_parser, 1))
