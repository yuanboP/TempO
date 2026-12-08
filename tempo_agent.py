"""TempoTerminus2 — Terminus 2 + dev-loop Sentry (L2, pure observability).

Wraps test/build commands with an integer-second timing sentinel to capture PURE
execution time (not generation latency), tracks per-command-template cost history,
and injects a FACTUAL regression line into the observation — no directive, no
graded-metric name. Enable via `--agent tempo_agent:TempoTerminus2`.

Run from this dir so the module is importable (harbor adds cwd to sys.path), or
set PYTHONPATH. Reuses scripts/tempo_core.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "scripts"))
from tempo_core import TempoMonitor, is_wrappable  # noqa: E402

from harbor.agents.terminus_2.terminus_2 import Terminus2  # noqa: E402

_SENTINEL = "__TEMPO_T"
# matches the line the wrapper prints: "__TEMPO_T <seconds>"
_SENTINEL_RE = re.compile(rf"^{_SENTINEL} (\d+)\s*$", re.M)


class TempoTerminus2(Terminus2):
    @staticmethod
    def name() -> str:
        return "tempo-terminus-2"

    def __init__(self, *args, tempo_ratio=2.0, tempo_floor_sec=10.0, **kwargs):
        super().__init__(*args, **kwargs)
        self._tempo = TempoMonitor(ratio_threshold=float(tempo_ratio),
                                   floor_sec=float(tempo_floor_sec))
        # remember the raw command text for a wrapped keystroke, keyed by sentinel order
        self._tempo_pending: list[str] = []

    # --- stage 1: measure. Wrap test/build commands with a sentinel. ---
    def _wrap(self, keystrokes: str) -> str:
        # only wrap a single-line, non-heredoc test/build command (is_wrappable guards)
        if not is_wrappable(keystrokes):
            return keystrokes  # everything else sent verbatim
        body = keystrokes.rstrip("\n")
        # POSIX sh, integer seconds, no bc; sentinel printed AFTER the command completes
        wrapped = (f'__t0=$(date +%s); {body}; '
                   f'echo "{_SENTINEL} $(( $(date +%s) - __t0 ))"\n')
        self._tempo_pending.append(body)
        return wrapped

    async def _execute_commands(self, commands, session):
        for c in commands:
            c.keystrokes = self._wrap(c.keystrokes)
        return await super()._execute_commands(commands, session)

    # --- stages 2-4: parse sentinel, detect regression, inject FACT; strip sentinel from view ---
    def _tempo_process(self, terminal_output: str) -> str:
        injections = []
        for m in _SENTINEL_RE.finditer(terminal_output):
            exec_sec = int(m.group(1))
            cmd = self._tempo_pending.pop(0) if self._tempo_pending else ""
            line = self._tempo.check(cmd, exec_sec)
            if line:
                injections.append(line)
        # strip sentinel lines so the agent never sees the raw wrapper output
        cleaned = _SENTINEL_RE.sub("", terminal_output)
        if injections:
            cleaned = cleaned.rstrip() + "\n\n" + "\n".join(injections) + "\n"
        return cleaned

    async def _run_agent_loop(self, *args, **kwargs):
        # hook observation construction by wrapping _limit_output_length, which is
        # the last transform applied before the observation is built (terminus_2:1424)
        orig = self._limit_output_length

        def limited(output, *a, **k):
            return orig(self._tempo_process(output), *a, **k)

        self._limit_output_length = limited  # type: ignore[method-assign]
        try:
            return await super()._run_agent_loop(*args, **kwargs)
        finally:
            self._limit_output_length = orig  # type: ignore[method-assign]
