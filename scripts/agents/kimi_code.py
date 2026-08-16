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
        self._version: str | None = kwargs.pop("version", None)
        self._max_context: int = int(kwargs.pop("max_context_size", 262144))
        if self._effort and self._effort not in self.VALID_EFFORTS:
            raise ValueError(f"reasoning_effort must be one of {self.VALID_EFFORTS}")
        super().__init__(*args, **kwargs)

    def get_version_command(self) -> str | None:
        return "kimi --version"

    async def install(self, environment: BaseEnvironment) -> None:
        spec = f"@{self._version}" if self._version else ""
        # Node 20+ is required (kimi-code's bundle uses the /v regex flag; Node
        # 18 dies at import). Fetch the official binary tarball rather than
        # going through NodeSource: that path runs apt-get update twice and
        # blew past harbor's 360s agent-setup timeout on the heavier repos.
        await self.exec_as_root(
            environment,
            command=(
                "set -euo pipefail; "
                'ver=$(node -v 2>/dev/null | sed "s/^v//" | cut -d. -f1 || echo 0); '
                'if [ "${ver:-0}" -lt 20 ]; then '
                '  arch=$(uname -m); '
                '  case "$arch" in x86_64) a=x64;; aarch64|arm64) a=arm64;; *) a=x64;; esac; '
                '  curl -fsSL "https://nodejs.org/dist/v22.14.0/node-v22.14.0-linux-$a.tar.xz" '
                '    -o /tmp/node.tar.xz && '
                "  mkdir -p /opt/node && tar -xJf /tmp/node.tar.xz -C /opt/node --strip-components=1 && "
                "  ln -sf /opt/node/bin/node /usr/local/bin/node && "
                "  ln -sf /opt/node/bin/npm /usr/local/bin/npm && "
                "  ln -sf /opt/node/bin/npx /usr/local/bin/npx; "
                "fi; "
                "node --version; "
                f"npm install -g @moonshot-ai/kimi-code{spec}; "
                "ln -sf $(npm root -g)/@moonshot-ai/kimi-code/dist/main.mjs /usr/local/bin/kimi 2>/dev/null || true; "
                # kimi-code's Grep tool shells out to ripgrep; its own bootstrap
                # download fails in the airgapped sandbox. Best-effort only.
                "(command -v rg >/dev/null || (apt-get update -qq && apt-get install -y -qq ripgrep)) || true"
            ),
            env={"DEBIAN_FRONTEND": "noninteractive"},
        )

    def _config_toml(self) -> str:
        """Kimi Code reads models and the effort tier from config.toml."""
        model = (self.model_name or "kimi-k3").split("/")[-1]
        lines = [
            'default_model = "harbor/%s"' % model,
            "",
            "[providers.harbor]",
            'type = "openai"',
            'api_key = "%s"' % (self._api_key or ""),
            'base_url = "%s"' % (self._base_url or ""),
            "",
            '[models."harbor/%s"]' % model,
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
