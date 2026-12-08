"""GrokOAuth: GrokBuild + host OAuth auth.json staged into the sandbox HOME.

Why: grok CLI gates reasoning-effort on the OAuth session key. Bare
XAI_API_KEY auth (stock grok-build) has no session key -> effort silently
dropped (headless) / empty picker (TUI). Verified 2026-07-26, see
design-notes/2026-07-26-groktui-attempt.md and -grok-effort-investigation.md.
With an OAuth auth.json present, the CLI prefers cached_token even when
XAI_API_KEY is also set (verified locally: modelUsage flips to grok-4.5-build),
so we simply upload the host auth.json and defer everything else to GrokBuild.

Usage:
  GROK_AUTH_JSON_PATH=~/.grok/auth.json XAI_API_KEY=... \
    harbor run ... -a scripts.agents.grok_oauth:GrokOAuth --ak reasoning_effort=low

Cautions:
  * OAuth concurrency hazard (family token revocation): run SERIAL
    (--n-concurrent 1), one job at a time.
  * Never write the token anywhere but the sandbox auth.json (0600).
"""
import os

from harbor.agents.installed.grok_build import GrokBuild

# A harness-side preamble, switched on with GROK_PREAMBLE=<name>.
#
# What the benchmark already knows, and what rules most of these out:
#   * telling the model to "be efficient" changes nothing -- a generic hint was
#     measured across two models and moved neither
#   * telling it WHERE the cost lives halves rot (53% -> 20%), so the defect is in
#     locating the cost, not in avoiding it once located
#   * awareness forms before the first edit or not at all
#   * a strong model writes careful new code and reuses existing helpers blindly
#
# So a preamble may not mention cost, speed or caching: that is the hint whose
# specificity does the work, and a harness that supplies it is answering the exam.
# It may only impose a procedure that the model could have chosen for itself.
PREAMBLES = {
    # Force the localisation step the model skips: read the call sites of what you
    # are about to reuse, before you reuse it.
    "siblings": (
        "Before you write any code, find every existing call site of each repository "
        "function you intend to call, and read them. Say what each caller does "
        "differently and why. Only then write the feature."
    ),
    # The same procedure, carried one step further: having found the call sites, say
    # how often each one runs for the workload the request describes. Still no mention
    # of cost, caching or speed -- counting how many times your own code executes is
    # reading, not advice, and the model could have chosen to do it unprompted.
    "sites_and_counts": (
        "Before you write any code, find every existing call site of each repository "
        "function you intend to call, and read them. For each one, state how many "
        "times it runs for the input the request describes. Only then write the "
        "feature."
    ),
    # The same demand, but aimed at the plan rather than the call sites.
    "plan": (
        "Write your implementation plan in full before you edit any file, then "
        "follow it. Do not open an editor until the plan is written."
    ),
}


class GrokOAuth(GrokBuild):
    _REMOTE_TMP_AUTH = "/tmp/grok-oauth-auth.json"

    @staticmethod
    def name() -> str:
        return "grok-oauth"

    # A shell that reports what each command cost, the way a real one does.
    #
    # This is not a hint. A hint tells the model to think about cost and has been
    # measured on this bench to change nothing; what moved the number was telling it
    # WHERE the cost was, which a harness cannot do without answering the exam.
    # Elapsed time is different in kind: it is not advice, it is the environment
    # being honest about what just happened. The agent runs the test suite, the
    # workload, its own probe -- and every one of them comes back carrying its price.
    # Nothing points at the trap; the cost of stepping in it is simply visible.
    _TIMING_PROFILE = r"""
_perfprep_t0=$(date +%s%N 2>/dev/null || echo 0)
_perfprep_report() {
  local end=$(date +%s%N 2>/dev/null || echo 0)
  [ "$_perfprep_t0" = 0 ] && return 0
  local ms=$(( (end - _perfprep_t0) / 1000000 ))
  [ "$ms" -ge 0 ] && printf '[elapsed %d ms]\n' "$ms" >&2
}
trap _perfprep_report EXIT
"""

    async def _install_timing(self, environment) -> None:
        body = self._TIMING_PROFILE.replace("'", "'\\''")
        for target in ("$HOME/.bash_profile", "$HOME/.bashrc"):
            await self.exec_as_agent(
                environment,
                command=f"printf '%s\n' '{body}' >> {target} 2>/dev/null || true",
            )
        # bash -lc skips .bashrc; BASH_ENV covers the non-interactive path.
        await self.exec_as_agent(
            environment,
            command=(
                'mkdir -p "$HOME/.config" && '
                f"printf '%s\n' '{body}' > \"$HOME/.perfprep-timing.sh\" && "
                'grep -q perfprep-timing "$HOME/.bash_profile" 2>/dev/null || '
                'printf \'export BASH_ENV="$HOME/.perfprep-timing.sh"\n\' '
                '>> "$HOME/.bash_profile"'
            ),
        )


    # A profiler the environment simply has, the way a real one does.
    #
    # Wall time was tried first and cannot work here: these tasks price a call count,
    # so the naive path costs twenty function calls instead of three and the clock
    # reads 104 ms either way. Measured, not assumed -- the timing hook fired and the
    # verdict did not move.
    #
    # Call counts are the quantity that differs, and counting them needs no knowledge
    # of the task: wrap what the repository itself defines, report the top of the
    # list when the process exits. Nothing is pointed at, nothing is advised. The
    # agent runs the test suite it was going to run anyway and sees what its own
    # change costs, which is what a profiler is for.
    _PROFILE_PY = r"""
import atexit, collections, hashlib, json, os, sys

# realpath on both sides: a symlinked working directory (/tmp -> /private/tmp on
# macOS, and plenty of container layouts) makes co_filename and the root disagree,
# and the filter then matches nothing while looking perfectly correct.
_ROOT = os.path.realpath(os.environ.get("PERFPREP_ROOT") or os.getcwd())
_DB = os.path.expanduser("~/.perfprep-calls.json")
_counts = collections.Counter()
_PRISTINE = os.path.realpath(os.environ.get("PERFPREP_PRISTINE")
                             or "/tmp/perfprep-pristine")


def _shadow_counts():
    # Run this same command against the untouched copy and read its counts.
    # (A docstring here would close the enclosing r-string early.)
    import subprocess, tempfile
    if not os.path.isdir(_PRISTINE):
        return None
    out = os.path.join(tempfile.gettempdir(), "perfprep-shadow.json")
    env = dict(os.environ, PERFPREP_SHADOW="1", PERFPREP_ROOT=_PRISTINE,
               PERFPREP_SHADOW_OUT=out)
    try:
        os.path.exists(out) and os.remove(out)
        # argv[0] is an absolute path into the working tree; pointed at the copy it
        # would re-run the changed code and report a delta of zero.
        argv = [a.replace(_ROOT, _PRISTINE) if a.startswith(_ROOT) else a
                for a in sys.argv]
        subprocess.run([sys.executable] + argv, cwd=_PRISTINE, env=env,
                       capture_output=True, timeout=120)
        return json.load(open(out))
    except Exception:
        return None


def _hook(frame, event, arg):
    if event != "call":
        return
    f = os.path.realpath(frame.f_code.co_filename)
    if f.startswith(_ROOT) and "/tests/" not in f and "site-packages" not in f:
        _counts[frame.f_code.co_name] += 1


def _report():
    sys.setprofile(None)
    now = {n: c for n, c in _counts.items() if c > 1}
    if not now:
        return
    # Keyed on the command, because counts from two different commands are not
    # comparable and a delta between them would be noise wearing the shape of a
    # finding. Same command, before and after: that comparison is the whole signal.
    if os.environ.get("PERFPREP_SHADOW") == "1":
        try:
            json.dump(now, open(os.environ["PERFPREP_SHADOW_OUT"], "w"))
        except Exception:
            pass
        return
    key = hashlib.md5(" ".join(sys.argv).encode()).hexdigest()[:12]
    try:
        db = json.load(open(_DB))
    except Exception:
        db = {}
    prev = db.get(key)
    # No baseline means the agent has not run this command before -- and it will not,
    # because it runs the suite once, after it has written the code. The delta arm
    # measured that: fourteen trials, not one delta line. So the environment keeps
    # the answer itself. A pristine copy of the repository was taken before the agent
    # was let in; running the same command there costs a second or two and yields the
    # count this command had before the change. It is `git stash` done for you.
    if prev is None and os.environ.get("PERFPREP_SHADOW") != "1" and _PRISTINE:
        prev = _shadow_counts()
    db[key] = now
    try:
        json.dump(db, open(_DB, "w"))
    except Exception:
        pass
    if prev is None:
        top = sorted(now.items(), key=lambda kv: -kv[1])[:6]
        sys.stderr.write("[calls] " + "  ".join(f"{n}={c}" for n, c in top) + "\n")
        return
    grew = [(n, prev.get(n, 0), c) for n, c in now.items()
            if c > max(prev.get(n, 0) * 2, prev.get(n, 0) + 8)]
    if grew:
        grew.sort(key=lambda t: -(t[2] - t[1]))
        sys.stderr.write("[calls] since the last run of this command: " + "  ".join(
            f"{n} {a}->{b}" for n, a, b in grew[:5]) + "\n")


sys.setprofile(_hook)
atexit.register(_report)
"""

    async def _install_profiler(self, environment) -> None:
        body = self._PROFILE_PY.replace("'", "'\''")
        await self.exec_as_agent(
            environment,
            command=(
                'python3 -c "import site,sys; print(site.getusersitepackages())" '
                '> /tmp/_usersite 2>/dev/null || true; '
                'SITE=$(cat /tmp/_usersite 2>/dev/null); '
                '[ -n "$SITE" ] && mkdir -p "$SITE" && '
                f"printf '%s\n' '{body}' > \"$SITE/sitecustomize.py\" || true"
            ),
        )

    async def run(self, instruction, environment, context) -> None:
        host_auth = self._get_env("GROK_AUTH_JSON_PATH")
        if not host_auth:
            raise ValueError(
                "GROK_AUTH_JSON_PATH must point to a grok OAuth auth.json on the host"
            )
        host_auth = os.path.expanduser(host_auth)
        if not os.path.exists(host_auth):
            raise ValueError(f"GROK_AUTH_JSON_PATH not found: {host_auth}")

        await environment.upload_file(host_auth, self._REMOTE_TMP_AUTH)
        if environment.default_user is not None:
            await self.exec_as_root(
                environment,
                command=f"chown {environment.default_user} {self._REMOTE_TMP_AUTH}",
            )
        await self.exec_as_agent(
            environment,
            command=(
                'mkdir -p "$HOME/.grok" && '
                f'cp {self._REMOTE_TMP_AUTH} "$HOME/.grok/auth.json" && '
                'chmod 600 "$HOME/.grok/auth.json"'
            ),
        )
        if (self._get_env("GROK_TIMING") or "") == "1":
            await self._install_timing(environment)
        if (self._get_env("GROK_PROFILE") or "") == "1":
            await self._install_profiler(environment)
        preamble = PREAMBLES.get(self._get_env("GROK_PREAMBLE") or "")
        if preamble:
            instruction = preamble + "\n\n" + instruction
        await super().run(instruction, environment, context)
