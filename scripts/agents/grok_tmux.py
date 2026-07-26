"""Project-local custom Harbor agent: drive xAI's grok CLI in INTERACTIVE TUI
mode (via tmux) instead of headless.

Motivation
----------
grok CLI 0.2.112 in the Modal sandbox silently drops ``--reasoning-effort`` in
*headless* mode ("WARN xai_grok_pager::headless: model does not support
reasoning effort; ignoring"), while the interactive TUI exposes a working
``/effort`` picker (verified locally: it prints "Switched to Grok 4.5 (high
effort)" and the footer flips to ``Grok 4.5 (high)``). This agent launches the
TUI under tmux, applies the effort via the ``/effort`` picker, pastes the task
instruction, waits for the turn to finish, and reuses ``GrokBuild``'s session
-> ATIF trajectory conversion.

Reuse
-----
Subclasses :class:`GrokBuild` so we inherit:
  * ``install`` (grok CLI install script + procps/curl),
  * ``_build_write_config_command`` / ``_build_config_toml`` (auto-update off,
    telemetry off, codebase-upload off, web-search off),
  * ``_find_chat_history_path`` / ``_convert_messages_to_trajectory`` /
    ``populate_context_post_run`` (chat_history.jsonl -> trajectory.json).

Key learnings baked in (from local tmux driving of grok 0.2.112):
  * A first-run modal "Run Grok Build in a project directory?" intercepts
    keystrokes; it MUST be dismissed (Enter) before anything else. Failing to
    do so makes ``/effort`` appear to silently no-op.
  * The ``/effort`` flow is: clear input (Escape + C-u), type ``/effort``,
    Enter (opens the level picker with High highlighted), Down x{0,1,2} to
    reach high/medium/low, Tab (accept highlighted into the buffer), Enter
    (submit). Success signal: footer contains ``(<level>)`` and/or the line
    "Switched to Grok 4.5 (<level> effort)".

Custom kwargs (``--ak key=value``):
  * ``probe_only`` (bool, default false): Phase-0 mode. Launch TUI, dismiss
    modal, drive ``/effort``, dump the pane to ``/logs/agent/tui-probe.txt``,
    then quit WITHOUT sending the task instruction.
  * ``tui_startup_wait_sec`` (int, default 35): max seconds to wait for the TUI
    to render / dismiss the startup modal.
  * ``idle_poll_sec`` (int, default 6): pane poll interval while waiting for a
    turn to complete.
  * ``idle_stable_sec`` (int, default 25): a turn is considered done when the
    pane has no visible "working" marker AND is unchanged for this long.
  * ``hard_timeout_sec`` (int, default 780): absolute ceiling on the run phase.
  * ``pane_width`` / ``pane_height`` (int): tmux pane geometry.
  * ``reasoning_effort`` (enum, inherited from GrokBuild, default "high"):
    applied via ``/effort``.
"""

import asyncio
import shlex
import time
from pathlib import Path
from typing import override

from harbor.agents.installed.grok_build import GrokBuild
from harbor.agents.terminus_2.tmux_session import TmuxSession
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext
from harbor.models.trial.paths import EnvironmentPaths
from harbor.utils.env import parse_bool_env_value


class GrokTmux(GrokBuild):
    """Run grok in its interactive TUI, driven over tmux, to apply effort."""

    # Order the /effort picker lists its rows in; index = number of Down presses
    # needed from the top (High is highlighted when the picker opens).
    _EFFORT_ROW_ORDER = ["high", "medium", "low"]

    # Substrings that indicate a turn is still in progress (spinner / interrupt
    # hints grok renders while streaming).
    _WORKING_MARKERS = (
        "Responding",
        "esc to interrupt",
        "Esc:cancel",
        "[stop]",
        "Thinking",
        "Working",
    )

    def __init__(
        self,
        *args,
        probe_only: bool | str = False,
        tui_startup_wait_sec: int | str = 35,
        idle_poll_sec: int | str = 6,
        idle_stable_sec: int | str = 25,
        hard_timeout_sec: int | str = 780,
        pane_width: int | str = 200,
        pane_height: int | str = 50,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._probe_only = parse_bool_env_value(probe_only, name="probe_only")
        self._tui_startup_wait_sec = int(tui_startup_wait_sec)
        self._idle_poll_sec = int(idle_poll_sec)
        self._idle_stable_sec = int(idle_stable_sec)
        self._hard_timeout_sec = int(hard_timeout_sec)
        self._pane_width = int(pane_width)
        self._pane_height = int(pane_height)
        self._session: TmuxSession | None = None

    @staticmethod
    @override
    def name() -> str:
        return "grok-tmux"

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        # grok CLI + procps/curl/ca-certs (GrokBuild handles image families).
        await super().install(environment)
        # tmux is required to drive the TUI. TmuxSession can also install it at
        # run time, but doing it in setup keeps it off the agent-phase clock.
        await self.exec_as_root(
            environment,
            command=(
                "if command -v tmux >/dev/null 2>&1; then :;"
                " elif command -v apt-get >/dev/null 2>&1; then"
                "  DEBIAN_FRONTEND=noninteractive apt-get update &&"
                "  DEBIAN_FRONTEND=noninteractive apt-get install -y tmux;"
                " elif command -v apk >/dev/null 2>&1; then apk add --no-cache tmux;"
                " elif command -v dnf >/dev/null 2>&1; then dnf install -y tmux;"
                " elif command -v yum >/dev/null 2>&1; then yum install -y tmux;"
                " fi"
            ),
            env={"DEBIAN_FRONTEND": "noninteractive"},
        )

    # --- pane helpers -----------------------------------------------------

    async def _capture(self, entire: bool = False) -> str:
        assert self._session is not None
        return await self._session.capture_pane(capture_entire=entire)

    async def _keys(self, keys: list[str], pause: float = 0.6) -> None:
        assert self._session is not None
        await self._session.send_keys(keys=keys, min_timeout_sec=pause)

    async def _clear_input(self) -> None:
        # Escape closes any open popup/command chip; C-u kills the input line so
        # a residual "/effort " prefix can't produce "/effort /effort <level>".
        await self._keys(["Escape"], pause=0.3)
        await self._keys(["C-u"], pause=0.3)

    async def _wait_ready_and_dismiss_modal(self) -> str:
        """Poll until the TUI is interactive, dismissing the first-run project
        modal if it appears. Returns the last captured pane."""
        deadline = time.time() + self._tui_startup_wait_sec
        pane = ""
        dismissed = False
        while time.time() < deadline:
            await asyncio.sleep(3)
            pane = await self._capture()
            low = pane.lower()
            if not dismissed and "project directory" in low:
                # Accept option 1 (current directory).
                self.logger.debug("grok-tmux: dismissing project-directory modal")
                await self._keys(["Enter"], pause=1.5)
                dismissed = True
                continue
            # Ready when the prompt box is drawn and no modal is up.
            if "always-approve" in low or "shortcuts" in low:
                if "project directory" not in low:
                    return pane
        return pane

    def _footer_effort(self, pane: str) -> str | None:
        """Extract the effort shown in the footer, e.g. 'Grok 4.5 (high)'."""
        import re

        m = re.search(r"Grok[^\n(]*\(([a-z]+)\)\s*(?:·|·|-)?\s*always-approve", pane, re.I)
        return m.group(1).lower() if m else None

    async def _set_effort(self, level: str) -> tuple[bool, str]:
        """Drive the /effort picker to *level*. Returns (ok, pane)."""
        level = level.lower()
        if level not in self._EFFORT_ROW_ORDER:
            self.logger.debug(
                "grok-tmux: effort %r not selectable via /effort picker; "
                "leaving TUI default",
                level,
            )
            return False, await self._capture()

        for attempt in range(2):
            await self._clear_input()
            await self._keys(["/effort"], pause=0.8)
            await self._keys(["Enter"], pause=1.3)  # open picker (High highlighted)
            for _ in range(self._EFFORT_ROW_ORDER.index(level)):
                await self._keys(["Down"], pause=0.4)
            await self._keys(["Tab"], pause=0.8)  # accept highlighted -> buffer
            buf = await self._capture()
            await self._keys(["Enter"], pause=1.5)  # submit
            pane = await self._capture()
            if (
                self._footer_effort(pane) == level
                or f"({level} effort)" in pane.lower()
            ):
                self.logger.debug("grok-tmux: effort set to %s", level)
                return True, pane
            self.logger.debug(
                "grok-tmux: effort set attempt %d did not confirm (buffer=%r)",
                attempt + 1,
                buf.strip()[-80:],
            )
        return False, await self._capture()

    def _is_working(self, pane: str) -> bool:
        return any(m in pane for m in self._WORKING_MARKERS)

    async def _wait_turn_complete(self, budget_sec: int) -> None:
        """Wait until the current turn is idle: no working marker and no pane
        change for ``idle_stable_sec``, or the budget expires."""
        deadline = time.time() + budget_sec
        last = await self._capture(entire=True)
        stable_since = time.time()
        # Give the turn a moment to actually start before checking idleness.
        await asyncio.sleep(min(self._idle_poll_sec, 5))
        while time.time() < deadline:
            await asyncio.sleep(self._idle_poll_sec)
            pane = await self._capture(entire=True)
            working = self._is_working(pane)
            if pane != last:
                last = pane
                stable_since = time.time()
            if not working and (time.time() - stable_since) >= self._idle_stable_sec:
                self.logger.debug("grok-tmux: turn idle; stopping wait")
                return
        self.logger.debug("grok-tmux: turn wait hit budget %ss", budget_sec)

    async def _paste_and_submit(self, text: str) -> None:
        """Paste multiline *text* via tmux bracketed paste, then submit.

        Bracketed paste (paste-buffer -p) preserves newlines inside grok's
        multiline input instead of submitting each line, so a single trailing
        Enter sends the whole instruction.
        """
        assert self._session is not None
        import base64
        import uuid as _uuid

        token = _uuid.uuid4().hex
        path = f"/tmp/.grok-tmux-instr-{token}"
        b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
        # Stage the file (exec bypasses tmux's command-length limit).
        for off in range(0, len(b64), 60000):
            chunk = b64[off : off + 60000]
            redirect = ">>" if off else ">"
            await environment_exec(
                self._session, f"printf %s {shlex.quote(chunk)} | base64 -d {redirect} {shlex.quote(path)}"
            )
        await environment_exec(
            self._session,
            f"tmux load-buffer -b grokinstr-{token} {shlex.quote(path)} && "
            f"tmux paste-buffer -p -b grokinstr-{token} -t {shlex.quote(self.name())}",
        )
        await environment_exec(self._session, f"rm -f {shlex.quote(path)}")
        await asyncio.sleep(1.0)
        await self._keys(["Enter"], pause=1.0)

    async def _quit_tui(self) -> None:
        try:
            await self._clear_input()
            await self._keys(["/exit"], pause=0.5)
            await self._keys(["Enter"], pause=1.5)
        except Exception:
            self.logger.debug("grok-tmux: /exit failed; killing pane", exc_info=True)

    # --- main entrypoint --------------------------------------------------

    @override
    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        instruction = self.render_instruction(instruction)

        api_key = self._get_env("XAI_API_KEY")
        if not api_key:
            raise ValueError(
                "XAI_API_KEY environment variable is required for grok-tmux. "
                "Set it via --ae XAI_API_KEY=..."
            )

        # Write ~/.grok/config.toml (auto-update off, telemetry off, upload off,
        # web-search off) -- inherited from GrokBuild.
        await self.exec_as_agent(
            environment, command=self._build_write_config_command()
        )

        agent_dir = EnvironmentPaths.agent_dir
        debug_log = (agent_dir / "grok-tui-debug.log").as_posix()

        tmux_env = {
            "XAI_API_KEY": api_key,
            "GROK_DISABLE_AUTOUPDATER": "1",
            "RUST_LOG": self._get_env("RUST_LOG") or "info",
            "TERM": "xterm-256color",
            "SHELL": "/bin/bash",
        }
        for k, v in self._extra_env.items():
            tmux_env.setdefault(k, v)

        # NB: extra_env={} so TmuxSession's own commands never emit ``-e``
        # (the sandbox ships an old tmux without ``new-session -e``). We start
        # the server ourselves via ``_start_tmux`` and only reuse this object's
        # send_keys/capture helpers.
        self._session = TmuxSession(
            session_name=self.name(),
            environment=environment,
            logging_path=agent_dir / "grok-tmux.pane",
            local_asciinema_recording_path=None,
            remote_asciinema_recording_path=None,
            pane_width=self._pane_width,
            pane_height=self._pane_height,
            extra_env={},
            user=environment.default_user,
        )
        await self._start_tmux(
            environment, tmux_env, (agent_dir / "grok-tmux.pane").as_posix()
        )

        model = self._model_slug or "grok-4.5"
        effort = self._resolved_flags.get("reasoning_effort")

        launch = (
            f'{self._PATH_EXPORT}; grok --no-alt-screen --model {shlex.quote(model)} '
            f"--always-approve --disable-web-search "
            f"--session-id {self._session_id} --debug --debug-file {shlex.quote(debug_log)}"
        )
        await self._keys([launch, "Enter"], pause=2.0)

        startup_pane = await self._wait_ready_and_dismiss_modal()

        # Snapshot the /effort picker (evidence of what levels are selectable).
        await self._clear_input()
        await self._keys(["/effort"], pause=0.8)
        await self._keys(["Enter"], pause=1.3)
        picker_pane = await self._capture()
        await self._keys(["Escape"], pause=0.4)

        applied_effort = False
        effort_pane = ""
        if effort:
            applied_effort, effort_pane = await self._set_effort(effort)

        # Pull debug-log evidence (warnings, session-key, catalog).
        grep_cmd = (
            f"grep -iE 'effort|session key|catalog|sampling|does not support|"
            f"ignoring|no selectable' {shlex.quote(debug_log)} 2>/dev/null | tail -40 || true"
        )
        grep_res = await environment.exec(command=grep_cmd, user=environment.default_user)
        debug_grep = (grep_res.stdout or "").strip()

        footer_after = self._footer_effort(effort_pane or startup_pane)

        probe_report = self._render_probe_report(
            model=model,
            effort=effort,
            applied=applied_effort,
            footer=footer_after,
            startup_pane=startup_pane,
            picker_pane=picker_pane,
            effort_pane=effort_pane,
            debug_grep=debug_grep,
        )
        # Write locally (host logs_dir) for guaranteed retrieval, and into the
        # container /logs/agent so it also lands in artifacts.
        try:
            (self.logs_dir / "tui-probe.txt").write_text(probe_report)
        except OSError:
            self.logger.debug("grok-tmux: failed to write local tui-probe.txt", exc_info=True)
        await self._write_container_file(
            environment, (agent_dir / "tui-probe.txt").as_posix(), probe_report
        )

        if self._probe_only:
            self.logger.info(
                "grok-tmux PROBE: model=%s effort=%s applied=%s footer=%s",
                model,
                effort,
                applied_effort,
                footer_after,
            )
            await self._quit_tui()
            await self._copy_sessions(environment)
            return

        # --- Phase 1 full run: paste the instruction and wait for the turn ---
        await self._clear_input()
        await self._paste_and_submit(instruction)
        await self._wait_turn_complete(self._hard_timeout_sec)

        # Persist full pane history for debugging.
        final_hist = await self._capture(entire=True)
        try:
            (self.logs_dir / "grok-tmux-final-pane.txt").write_text(final_hist)
        except OSError:
            pass
        await self._write_container_file(
            environment, (agent_dir / "grok-tmux-final-pane.txt").as_posix(), final_hist
        )

        await self._quit_tui()
        await self._copy_sessions(environment)

    # --- misc helpers -----------------------------------------------------

    async def _start_tmux(
        self, environment: BaseEnvironment, env: dict[str, str], log_path: str
    ) -> None:
        """Start the tmux server + session ourselves.

        The sandbox tmux predates ``new-session -e``, so we inject env by
        letting the tmux *server process* inherit it from this exec (env is
        never typed into the pane nor written to a file). The pane's
        ``bash --login`` inherits it from the server.
        """
        name = shlex.quote(self.name())
        start = (
            f"tmux new-session -x {self._pane_width} -y {self._pane_height} "
            f"-d -s {name} 'bash --login'; "
            f"tmux set-option -g history-limit 10000000; "
            f"tmux pipe-pane -t {name} 'cat >> {shlex.quote(log_path)}'"
        )
        result = await environment.exec(
            command=start, env=env, user=environment.default_user
        )
        if result.return_code != 0:
            raise RuntimeError(
                f"grok-tmux: failed to start tmux session: {result.stderr}"
            )

    async def _write_container_file(
        self, environment: BaseEnvironment, path: str, content: str
    ) -> None:
        import base64

        b64 = base64.b64encode(content.encode("utf-8")).decode("ascii")
        try:
            await environment.exec(
                command=(
                    f"mkdir -p {shlex.quote(str(EnvironmentPaths.agent_dir))} && "
                    f"printf %s {shlex.quote(b64)} | base64 -d > {shlex.quote(path)}"
                ),
                user=environment.default_user,
            )
        except Exception:
            self.logger.debug("grok-tmux: failed to write %s", path, exc_info=True)

    async def _copy_sessions(self, environment: BaseEnvironment) -> None:
        """Copy grok session files for host-side trajectory conversion (mirrors
        GrokBuild.run's finally block)."""
        try:
            sessions_target = EnvironmentPaths.agent_dir / "sessions"
            await self.exec_as_agent(
                environment,
                command=(
                    f"mkdir -p {EnvironmentPaths.agent_dir.as_posix()}\n"
                    'if [ -d "$HOME/.grok/sessions" ]; then\n'
                    f"  rm -rf {sessions_target.as_posix()}\n"
                    f'  cp -R "$HOME/.grok/sessions" {sessions_target.as_posix()}\n'
                    "fi"
                ),
            )
        except Exception:
            self.logger.debug("grok-tmux: failed to copy session files", exc_info=True)

    @staticmethod
    def _render_probe_report(
        *,
        model: str,
        effort: str | None,
        applied: bool,
        footer: str | None,
        startup_pane: str,
        picker_pane: str,
        effort_pane: str,
        debug_grep: str,
    ) -> str:
        sep = "=" * 78
        return "\n".join(
            [
                f"{sep}",
                "GROK TUI EFFORT PROBE",
                f"{sep}",
                f"model:            {model}",
                f"requested effort: {effort}",
                f"effort applied:   {applied}",
                f"footer effort:    {footer}",
                "",
                f"{sep}",
                "SLASH /effort PICKER (selectable levels)",
                f"{sep}",
                picker_pane,
                "",
                f"{sep}",
                "PANE AFTER STARTUP (modal dismissed)",
                f"{sep}",
                startup_pane,
                "",
                f"{sep}",
                "PANE AFTER SETTING EFFORT",
                f"{sep}",
                effort_pane,
                "",
                f"{sep}",
                "DEBUG LOG GREP (effort|session key|catalog|ignoring|no selectable)",
                f"{sep}",
                debug_grep or "(no matching debug lines)",
                "",
            ]
        )


async def environment_exec(session: TmuxSession, command: str):
    """Run a raw command in the session's environment as the session user."""
    return await session.environment.exec(command=command, user=session._user)
