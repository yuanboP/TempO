"""The release scanner's regex is the last gate before a public mirror, so it
gets a test with the shapes that actually fooled it.

Every MUST_MATCH entry is structurally identical to a key this project has
handled live, with the secret part replaced by filler of the same length and
character class. Nothing here is a real credential.

    python3 scripts/selftest_secret_regex.py
"""
import re, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_release import SECRET

# Assembled from fragments rather than written out, so this file does not
# itself trip the scanner it tests. A gate that reports its own test fixtures
# is a gate someone eventually switches off.
P = lambda *parts: "".join(parts)
MUST_MATCH = [
    # nodus: hyphen and underscore inside the first 20 chars -- the gap that
    # let a hardcoded key sit in five dispatch scripts and scan clean.
    P("ndk", "_", "M3QbImFILLER-FC_YKkoNkNKHLcg"),
    P("ndk", "_", "VG0JfillerfillerfillerA6M"),
    # OpenAI-compatible gateway: bare sk- + 64 hex, matched no branch before.
    P("sk", "-", "a1b2c3d4" * 8),
    # DashScope and MiniMax forms.
    P("sk", "-", "ws-H.PXIRXREfillerfillerfillerfillerfiller"),
    P("sk", "-", "api-l6VgbWzXZm4kXK8kvWXrFxY_jtyse7zbfiller"),
    # vendor prefixes that were already covered
    P("sk", "-", "proj-", "F" * 30),
    P("sk", "-", "ant-", "F" * 30),
    P("xai", "-", "F" * 20),
    P("ghp", "_", "F" * 36),
    P("-----BEGIN ", "OPENSSH PRIVATE ", "KEY-----"),
]

# Strings that appear in the tree and must stay clean, or the gate cries wolf
# and gets switched off.
MUST_NOT_MATCH = [
    "perfprep-dask-reverse-label-slicing",   # contains 'sk-reverse-label-slicing'
    "tasks_scored17/perfprep-dask-reverse-label-slicing/task.toml",
    "ghp_aBcDeFgH",                          # documentation placeholder
    "sk-ant-short",
    "ndk_short",
    "ask-for-the-model-name",
    "risk-weighted-score",
    # A slice of codex's encrypted reasoning payload: one unbroken base64 run,
    # with 'sk-' landing mid-token. The real sample that produced a false
    # credential report for release_trajectories.tar.gz, shortened here.
    "0hHaa3Msk-u9hoOSpAV" + "QwErTyUiOpAsDfGhJkLzXcVbNm0123456789aBcDeFgHiJkL",
    # The same shape with a delimiter in front is a genuine key and must match
    # (asserted in MUST_MATCH), so the guard has to be about the delimiter and
    # not about the length.
]

def main():
    bad = []
    for s in MUST_MATCH:
        if not SECRET.search(s):
            bad.append(f"MISSED  {s[:16]}... ({len(s)} chars)")
    for s in MUST_NOT_MATCH:
        m = SECRET.search(s)
        if m:
            bad.append(f"FALSE+  {s!r} matched {m.group(0)!r}")
    for line in bad:
        print(line)
    print(f"{len(MUST_MATCH)} must-match, {len(MUST_NOT_MATCH)} must-not-match, "
          f"{len(bad)} failure(s)")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
