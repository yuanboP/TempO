from oastdeck.errors import MalformedCard
from oastdeck.types import KilnCard, Stage

_KINDS = {"hold", "ramp", "air"}


def _parse_line(line: str, lineno: int) -> Stage | int:
    parts = line.split()
    if not parts:
        raise MalformedCard(f"line {lineno}: empty")
    head = parts[0].lower()
    if head == "air":
        if len(parts) != 2:
            raise MalformedCard(f"line {lineno}: air takes one number")
        try:
            pct = int(parts[1])
        except ValueError as exc:
            raise MalformedCard(f"line {lineno}: air is not an integer") from exc
        if pct < 0 or pct > 100:
            raise MalformedCard(f"line {lineno}: air must be 0..100")
        return pct
    if head not in ("hold", "ramp"):
        raise MalformedCard(f"line {lineno}: unknown verb {parts[0]!r}")
    if head == "hold":
        # hold <hours> at <temp>
        if len(parts) != 4 or parts[2].lower() != "at":
            raise MalformedCard(f"line {lineno}: expected 'hold <hours> at <temp>'")
        hours, temp = _num(parts[1], lineno), _num(parts[3], lineno)
        _check_hours_temp(hours, temp, lineno)
        return Stage("hold", hours, temp)
    # ramp <hours> to <temp>
    if len(parts) != 4 or parts[2].lower() != "to":
        raise MalformedCard(f"line {lineno}: expected 'ramp <hours> to <temp>'")
    hours, temp = _num(parts[1], lineno), _num(parts[3], lineno)
    _check_hours_temp(hours, temp, lineno)
    return Stage("ramp", hours, temp)


def _num(token: str, lineno: int) -> float:
    try:
        return float(token)
    except ValueError as exc:
        raise MalformedCard(f"line {lineno}: not a number {token!r}") from exc


def _check_hours_temp(hours: float, temp: float, lineno: int) -> None:
    if hours <= 0:
        raise MalformedCard(f"line {lineno}: hours must be positive")
    if temp < 30 or temp > 90:
        raise MalformedCard(f"line {lineno}: temp must be 30..90")


def _expand_setpoints(stages: list[Stage]) -> list[float]:
    curve: list[float] = []
    cursor = stages[0].temp_c if stages[0].temp_c is not None else 50.0
    for stage in stages:
        minutes = max(1, int(round(stage.hours * 60)))
        target = stage.temp_c if stage.temp_c is not None else cursor
        if stage.kind == "hold":
            curve.extend(target for _ in range(minutes))
            cursor = target
        elif stage.kind == "ramp":
            for step in range(1, minutes + 1):
                curve.append(cursor + (target - cursor) * step / minutes)
            cursor = target
    return curve


def transcribe_card(text: str) -> KilnCard:
    if not isinstance(text, str):
        raise MalformedCard("card text must be a string")
    stages: list[Stage] = []
    air_pct = 20
    saw_air = False
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        item = _parse_line(line, lineno)
        if isinstance(item, int):
            if saw_air:
                raise MalformedCard(f"line {lineno}: air already set")
            air_pct = item
            saw_air = True
            continue
        stages.append(item)
    if not stages:
        raise MalformedCard("card has no hold or ramp")
    setpoints = tuple(_expand_setpoints(stages))
    peak = max(setpoints)
    duration_h = len(setpoints) / 60.0
    return KilnCard(
        stages=tuple(stages),
        air_pct=air_pct,
        peak_c=peak,
        duration_h=duration_h,
        setpoints=setpoints,
    )
