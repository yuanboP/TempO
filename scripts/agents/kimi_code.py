"""KimiCode: harbor agent for the npm Kimi Code CLI, with reasoning effort wired.

Why not harbor's stock `kimi-cli` agent: that one installs the PyPI package
`kimi-cli`, whose config schema has only a boolean `default_thinking` and no
effort level at all (verified in kimi_cli/config.py 1.49.0). Passing
`--ak reasoning_effort=...` to it is silently dropped, so every "tier" runs at
the server default -- three runs that looked like three tiers were three
replicates of one setting.

Kimi Code (npm @moonshot-ai/kimi-code) does support it, through config.toml:

    [models."<alias>"]
    support_efforts = ["low", "medium", "high", "max"]
    default_effort  = "high"

Measured through the Modal endpoint, low vs max differ 277x in reasoning
characters, so the knob is real.

Interface differences from kimi-cli that this agent has to handle:
  * no --wire/--config-file/--afk; config comes from $KIMI_CODE_HOME/config.toml
  * one-shot runs use `-p/--prompt` with --output-format stream-json
  * --prompt cannot be combined with --yolo/--auto (prompt mode is already
    non-interactive and auto-approving)

Usage:
  harbor run -a scripts.agents.kimi_code:KimiCode -m kimi-k3 \
    --ak reasoning_effort=high \
    --ak base_url=https://<cliproxy>/v1 --ak api_key=<key>
"""
import json
import shlex
from typing import Any

from harbor.agents.installed.base import BaseInstalledAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

HOME = "/tmp/kimi-code-home"
STREAM = "/logs/agent/kimi-code.jsonl"


class KimiCode(BaseInstalledAgent):
    # Kimi K3 publishes exactly three tiers. Passing anything else (e.g.
    # "medium") is not an error: the CLI drops the unlisted value and the model
    # falls back to its default, so the run silently duplicates another tier.
    VALID_EFFORTS = ("low", "high", "max")

    @staticmethod
    def name() -> str:
        return "kimi-code"

    def __init__(self, *args, **kwargs):
        self._base_url: str | None = kwargs.pop("base_url", None)
        self._api_key: str | None = kwargs.pop("api_key", None)
        self._effort: str | None = kwargs.pop("reasoning_effort", None)
        # Not _version: BaseInstalledAgent.__init__ assigns self._version
        # for its own version check and runs after this, so a pinned
        # package version would silently be replaced by that value.
        self._pkg_version: str | None = kwargs.pop("pkg_version", None)
        self._max_context: int = int(kwargs.pop("max_context_size", 262144))
        if self._effort and self._effort not in self.VALID_EFFORTS:
            raise ValueError(f"reasoning_effort must be one of {self.VALID_EFFORTS}")
        super().__init__(*args, **kwargs)

    def get_version_command(self) -> str | None:
        return "kimi --version"

    async def install(self, environment: BaseEnvironment) -> None:
        spec = f"@{self._pkg_version}" if self._pkg_version else ""
        # Node 22.15+ is required: the bundle imports zlib.createZstdDecompress,
        # which does not exist before then. An image shipping Node 20 passes a
        # `-lt 20` gate and then dies at import with a SyntaxError, which the
        # verifier grades FAIL(correctness) -- the agent never reached its model.
        # Fetch the official binary tarball rather than going through NodeSource:
        # that path runs apt-get update twice and blew past harbor's 360s
        # agent-setup timeout on the heavier repos.
        # The new Node goes in /opt and stays there. Several task images install
        # their own Node into /usr/local and pin the version because the repo's
        # build and the oracle both need that exact one -- symlinking over
        # /usr/local/bin/node to satisfy the CLI would silently change the
        # runtime under test. `kimi` is a wrapper that names its interpreter, so
        # the image's node keeps owning PATH.
        await self.exec_as_root(
            environment,
            command=(
                "set -euo pipefail; "
                'ver=$(node -v 2>/dev/null | sed "s/^v//" | cut -d. -f1 || echo 0); '
                'if [ "${ver:-0}" -ge 22 ]; then NODE=$(command -v node); '
                '  NPM=$(command -v npm); '
                "else "
                '  arch=$(uname -m); '
                '  case "$arch" in x86_64) a=x64;; aarch64|arm64) a=arm64;; *) a=x64;; esac; '
                # The download dies mid-stream often enough to matter ("SSL_read
                # unexpected eof", "HTTP/2 stream not closed cleanly"), and a
                # truncated tarball then fails the agent setup, which the
                # verifier reports as the task failing. Verify the archive and
                # fetch it again if it is short.
                '  u="https://nodejs.org/dist/v22.20.0/node-v22.20.0-linux-$a.tar.xz"; '
                # A task image ships only what its own repo needs. jled has g++,
                # make, python3 and git -- no curl and no xz. Both are required
                # here and neither failure announces itself: without curl the
                # download never happens, and without xz `tar -xJf` reports
                # "Cannot exec: xz", which reads as a corrupt archive. Install
                # whichever is missing, nothing more.
                "  need=; "
                "  command -v curl >/dev/null 2>&1 || command -v wget >/dev/null 2>&1 "
                '    || need="$need curl ca-certificates"; '
                '  command -v xz >/dev/null 2>&1 || need="$need xz-utils"; '
                '  if [ -n "$need" ]; then '
                '    (apt-get update -qq && apt-get install -y -qq $need) '
                "      >/dev/null 2>&1 || true; "
                "  fi; "
                "  for i in 1 2 3 4 5; do "
                "    if command -v curl >/dev/null 2>&1; then "
                '      curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 "$u" '
                "        -o /tmp/node.tar.xz || true; "
                "    else "
                '      wget -q -O /tmp/node.tar.xz "$u" || true; '
                "    fi; "
                "    tar -tJf /tmp/node.tar.xz >/dev/null 2>&1 && break; "
                "    rm -f /tmp/node.tar.xz; sleep 5; "
                "  done; "
                # Name the step that failed. Letting tar report "cannot open"
                # sends the next reader looking at the wrong thing.
                "  if [ ! -s /tmp/node.tar.xz ]; then "
                '    echo "kimi-code setup: download of $u produced nothing '
                '(no fetcher, or the host is not in the allowlist)" >&2; exit 1; '
                "  fi; "
                "  if ! tar -tJf /tmp/node.tar.xz >/dev/null 2>&1; then "
                '    echo "kimi-code setup: downloaded $u but cannot read it '
                '(is xz available?)" >&2; exit 1; '
                "  fi; "
                "  mkdir -p /opt/node && tar -xJf /tmp/node.tar.xz -C /opt/node --strip-components=1; "
                "  NODE=/opt/node/bin/node; NPM=/opt/node/bin/npm; "
                "fi; "
                '"$NODE" --version; '
                # npm is a script with `#!/usr/bin/env node`. On an image with no
                # node of its own, calling /opt/node/bin/npm dies with
                # "env: 'node': No such file or directory" -- so put the new
                # node on PATH for this one command only, and leave the image's
                # PATH alone everywhere else.
                "for i in 1 2 3; do "
                f'  PATH="$(dirname "$NODE"):$PATH" "$NPM" install -g '
                f"    --prefix /opt/kimi @moonshot-ai/kimi-code{spec} && break; "
                "  sleep 10; "
                "done; "
                'main=/opt/kimi/lib/node_modules/@moonshot-ai/kimi-code/dist/main.mjs; '
                'printf \'#!/bin/sh\\nexec "%s" "%s" "$@"\\n\' "$NODE" "$main" > /usr/local/bin/kimi; '
                "chmod +x /usr/local/bin/kimi; "
                "kimi --version; "
                # kimi-code's Grep tool shells out to ripgrep; its own bootstrap
                # download fails in the airgapped sandbox. Best-effort only.
                "(command -v rg >/dev/null || (apt-get update -qq && apt-get install -y -qq ripgrep)) || true"
            ),
            env={"DEBIAN_FRONTEND": "noninteractive"},
        )

    def _config_toml(self) -> str:
        """Kimi Code reads models and the effort tier from config.toml."""
        # Keep the id exactly as the provider publishes it. Stripping at the last
        # "/" is right for "provider/model" shorthands but wrong for a gateway
        # whose real model id contains a slash: the sub2 gateway answers
        # "mistral-vibe/deepseek-v4-1-flash-1017" and rejects the bare tail with
        # model_not_found, which surfaces as every task failing.
        model = self.model_name or "kimi-k3"
        if "/" not in model:
            model = model.split("/")[-1]
        alias = model.replace("/", "--")
        lines = [
            'default_model = "harbor/%s"' % alias,
            "",
            "[providers.harbor]",
            'type = "openai"',
            'api_key = "%s"' % (self._api_key or ""),
            'base_url = "%s"' % (self._base_url or ""),
            "",
            '[models."harbor/%s"]' % alias,
            'provider = "harbor"',
            'model = "%s"' % model,
            "max_context_size = %d" % self._max_context,
            'capabilities = [ "thinking", "tool_use" ]',
            'reasoning_key = "reasoning_content"',
        ]
        if self._effort:
            # both keys: support_efforts gates what the CLI will send,
            # default_effort selects the tier for this run
            lines += [
                'support_efforts = [ "%s" ]' % self._effort,
                'default_effort = "%s"' % self._effort,
            ]
        return "\n".join(lines) + "\n"

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        cfg = shlex.quote(self._config_toml())
        await self.exec_as_agent(
            environment,
            command=f"mkdir -p {HOME} && printf '%s' {cfg} > {HOME}/config.toml",
        )
        # prompt mode is already non-interactive; --yolo/--auto are rejected with it
        await self.exec_as_agent(
            environment,
            command=(
                f'export KIMI_CODE_HOME={HOME}; '
                f'kimi -p {shlex.quote(instruction)} --output-format stream-json '
                f'> {STREAM} 2>&1 || true'
            ),
            env={"KIMI_CODE_HOME": HOME},
        )

    def parse_trajectory(self, *args: Any, **kwargs: Any) -> Any:
        """Stream-json is JSONL of {role,type,...} events; keep them verbatim."""
        try:
            raw = open(self.logs_dir / "kimi-code.jsonl", errors="replace").read()
        except OSError:
            return None
        steps = []
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                steps.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return steps or None
