"""Tempo L2 core: dev-loop Sentry. Four stages — measure / normalize+match /
change-detect / inject-fact. Pure observability: emits a FACTUAL line about the
agent's own tool-call cost change, NO directive, NO graded-metric name.

Measurement is pluggable: `sentinel` (live, wraps command for pure exec time) or
`harbor_timestamp` (replay, step-gap = exec + next-gen; confounded, for testing).
"""
import re

# --- stage 2: normalize (RAG match = template + dict lookup) ---
def template(ks: str) -> str | None:
    line = ks.strip().split("\n")[0].strip()
    if not line:
        return None
    t = line
    t = re.sub(r'/[^\s]+', '/PATH', t)
    t = re.sub(r'\b[0-9a-f]{7,40}\b', 'HASH', t)
    t = re.sub(r'\b\d+\b', 'N', t)
    t = re.sub(r'"[^"]*"', 'STR', t)
    t = re.sub(r"'[^']*'", 'STR', t)
    return re.sub(r'\s+', ' ', t)[:80]

# only monitor real test/build COMMAND invocations (anchored to command start,
# after optional `cd X &&`, env vars, `uv run`) — NOT the substring "test" in paths.
TESTBUILD = re.compile(
    r'^\s*(?:cd\s+\S+\s*&&\s*)?(?:[A-Z_]+=\S+\s+)*(?:uv\s+run\s+)?'
    r'(?:'
    r'pytest|py\.test|python[0-9.]*\s+-m\s+pytest|ctest'
    r'|make(?:\s|$)|cmake(?:\s|$)'
    r'|cargo\s+(?:test|build|check)|go\s+(?:test|build)|rustc\s'
    r'|npm\s+(?:test|run|ci|install)|pnpm\s+\S|yarn(?:\s|$)|tsc(?:\s|$)'
    r'|tox(?:\s|$)|nox(?:\s|$)|gradle\s|mvn\s'
    r')')

def is_wrappable(keystrokes: str) -> bool:
    """Safe to wrap with a timing sentinel: a single-line test/build command,
    no heredoc, no embedded newline (which would corrupt the wrapper)."""
    body = keystrokes.strip()
    if "<<" in body or "\n" in body:  # heredoc or multi-command → never wrap
        return False
    return bool(TESTBUILD.search(body))

class TempoMonitor:
    """Stages 2-4. Feed it (command, exec_seconds); it returns a factual
    injection string when a template regresses vs its own baseline, else None."""
    def __init__(self, ratio_threshold=2.0, floor_sec=10.0, testbuild_only=True):
        self.ratio = ratio_threshold
        self.floor = floor_sec
        self.testbuild_only = testbuild_only
        self._hist: dict[str, list[float]] = {}

    def check(self, cmd_text: str, exec_sec: float) -> str | None:
        if self.testbuild_only and not TESTBUILD.search(cmd_text.strip()):
            return None
        tpl = template(cmd_text)
        if tpl is None:
            return None
        hist = self._hist.get(tpl)
        line = None
        if hist:                                    # stage 3: regression vs own baseline
            baseline = hist[0]                      # first observed run
            if exec_sec > baseline * self.ratio and (exec_sec - baseline) > self.floor:
                # stage 4: inject FACT — no directive, no graded-metric name
                line = (f"[dev-loop] `{tpl}` took {exec_sec:.0f}s "
                        f"(first run: {baseline:.0f}s, {exec_sec/baseline:.1f}x)")
        self._hist.setdefault(tpl, []).append(exec_sec)
        return line


def demo():
    m = TempoMonitor(ratio_threshold=2.0, floor_sec=10.0)
    # same command text -> same template; cost grows across the codebase's growth
    assert m.check("pytest tests/unit", 28) is None       # first run, baseline=28
    assert m.check("ls -la", 40) is None                  # not test/build -> ignored
    assert m.check("pytest tests/unit", 35) is None        # 35/28=1.25x, under threshold
    fired = m.check("pytest tests/unit", 91)               # 91/28=3.25x, >10s -> fires
    assert fired and "3.2x" in fired and "91s" in fired, fired
    assert "refactor" not in fired.lower() and "erosion" not in fired.lower()  # no directive/graded metric
    # regression must clear BOTH ratio and floor: 6s->13s is 2.2x but only +7s -> no fire
    m2 = TempoMonitor()
    m2.check("make build", 6)
    assert m2.check("make build", 13) is None
    print("demo OK:", fired)

if __name__ == "__main__":
    demo()
