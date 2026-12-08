Give Pendulum its own timezone conversion behavior instead of delegating datetime handling to pytz, and make `create`, `convert`, `add`, and `subtract` return correct local times and offsets when crossing daylight-saving gaps and repeated hours.

Work in `/workspace/pendulum`. Preserve support for CPython 3.5 and the existing public API.
