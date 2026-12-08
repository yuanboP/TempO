"""Dsh: harbor agent for DeepSeek Harness (npm @deepseek-ai/dsh).

DeepSeek's own harness, so a DeepSeek column is measured on its native scaffold
rather than through another vendor's CLI. One task per run:

    dsh --profile headless --json --approval-policy never "<task>"

prints newline-delimited run events to stdout and exits, which is exactly the
shape harbor wants.

Four things about it are not guessable and each one cost a failed run:

  * The provider belongs to the `llm-pi-ai` plugin, not `llm`. That plugin
    registers an adapter only for providers in its own config, so a provider
    declared under `llm` fails at run time with NO_ADAPTER.
  * `api: openai-completions` has to be stated; without it there is no adapter
    either.
  * A gateway that proxies to a non-OpenAI upstream rejects the OpenAI-only
    parts of the request with a bare HTTP 422. Three compat switches remove
    them: `supportsDeveloperRole`, `supportsStore`, `maxTokensField`.
  * Node >= 24.9 is required by the package's own engines field.

The web tools are turned off. They are on by default (`tool-web.fetch: true`
plus a DeepSeek search plugin), and a trial that fetches the upstream fix is not
measuring the model.

Usage:
  harbor run -a scripts.agents.dsh:Dsh -m mistral-vibe/deepseek-v4-1-flash-1017 \
    --ak reasoning_effort=high --ak base_url=http://<gateway>/v1 --ak api_key=<key>
"""
import json
import shlex
from typing import Any

from harbor.agents.installed.base import BaseInstalledAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

HOME = "/tmp/dsh-home"
PATCH = "/tmp/dsh-gateway.yml"
STREAM = "/logs/agent/dsh.jsonl"
KEY_ENV = "DSH_GATEWAY_KEY"
NODE = "24.10.0"


class Dsh(BaseInstalledAgent):
    # The tier names the harness accepts; anything else is a config error rather
    # than a silent fallback, which is the failure mode worth avoiding.
    VALID_EFFORTS = ("off", "minimal", "low", "medium", "high", "xhigh", "max")

    @staticmethod
    def name() -> str:
        return "dsh"

    def __init__(self, *args, **kwargs):
        self._base_url: str | None = kwargs.pop("base_url", None)
        self._api_key: str | None = kwargs.pop("api_key", None)
        self._effort: str | None = kwargs.pop("reasoning_effort", None)
        # Not _version: BaseInstalledAgent.__init__ assigns self._version for
        # its own version check, and it runs after this, so the pinned package
        # version would silently become None and npm would be asked for
        # "@deepseek-ai/dsh@None".
        self._pkg_version: str = kwargs.pop("pkg_version", None) or "0.2.2-rc.1"
        self._context_window: int = int(kwargs.pop("context_window", 1048576))
        if self._effort and self._effort not in self.VALID_EFFORTS:
            raise ValueError(f"reasoning_effort must be one of {self.VALID_EFFORTS}")
        super().__init__(*args, **kwargs)

    def get_version_command(self) -> str | None:
        return "dsh --version"

    async def install(self, environment: BaseEnvironment) -> None:
        # Node goes in /opt and the launcher names its interpreter. Several task
        # images install their own Node and pin the version because the repo's
        # build and the oracle need that exact one; putting a new node on PATH
        # would change the runtime under test.
        await self.exec_as_root(
            environment,
            command=(
                "set -euo pipefail; "
                'ver=$(node -v 2>/dev/null | sed "s/^v//" | cut -d. -f1 || echo 0); '
                # >= 25 rather than >= 24: the requirement is 24.9 and a major
                # check cannot express a minor, so a 24.x image gets its own
                # copy instead of a version that might be 24.8.
                'if [ "${ver:-0}" -ge 25 ]; then NODE=$(command -v node); '
                "  NPM=$(command -v npm); "
                "else "
                '  arch=$(uname -m); '
                '  case "$arch" in x86_64) a=x64;; aarch64|arm64) a=arm64;; *) a=x64;; esac; '
                f'  u="https://nodejs.org/dist/v{NODE}/node-v{NODE}-linux-$a.tar.xz"; '
                # An image ships only what its own repo needs; curl and xz are
                # both frequently absent, and neither failure announces itself.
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
                "  if [ ! -s /tmp/node.tar.xz ]; then "
                '    echo "dsh setup: download of $u produced nothing (no fetcher, '
                'or the host is not in the allowlist)" >&2; exit 1; '
                "  fi; "
                "  if ! tar -tJf /tmp/node.tar.xz >/dev/null 2>&1; then "
                '    echo "dsh setup: downloaded $u but cannot read it (is xz '
                'available?)" >&2; exit 1; '
                "  fi; "
                "  mkdir -p /opt/node24 && tar -xJf /tmp/node.tar.xz -C /opt/node24 "
                "    --strip-components=1; "
                "  NODE=/opt/node24/bin/node; NPM=/opt/node24/bin/npm; "
                "fi; "
                '"$NODE" --version; '
                # npm's shebang is `#!/usr/bin/env node`, so on an image with no
                # node of its own it needs the new one on PATH for this command.
                "for i in 1 2 3; do "
                f'  PATH="$(dirname "$NODE"):$PATH" "$NPM" install -g --prefix /opt/dsh '
                f'    @deepseek-ai/dsh@{self._pkg_version} && break; '
                "  sleep 10; "
                "done; "
                "main=/opt/dsh/lib/node_modules/@deepseek-ai/dsh/lib/bin.js; "
                '[ -s "$main" ] || { echo "dsh setup: $main missing after install" >&2; '
                "  exit 1; }; "
                # dsh resolves its plugin bundles relative to its own install, and
                # spawns helpers that expect `node` on PATH, so the launcher adds
                # only its own node directory in front.
                'printf \'#!/bin/sh\\nPATH="%s:$PATH" exec "%s" "%s" "$@"\\n\' '
                '  "$(dirname "$NODE")" "$NODE" "$main" > /usr/local/bin/dsh; '
                "chmod +x /usr/local/bin/dsh; "
                "dsh --version"
            ),
            env={"DEBIAN_FRONTEND": "noninteractive"},
        )

    def _patch_yaml(self) -> str:
        """The profile overlay: gateway provider, tier, and no web access."""
        model = self.model_name or "deepseek-flash"
        effort = self._effort or "high"
        return "\n".join([
            "- id: llm-pi-ai",
            "  config:",
            "    providers:",
            "      gateway:",
            "        api: openai-completions",
            '        baseURL: "%s"' % (self._base_url or ""),
            "        apiKeyEnv: %s" % KEY_ENV,
            "        models:",
            '          - id: "%s"' % model,
            "            name: gateway model",
            "            contextWindow: %d" % self._context_window,
            "            reasoningEfforts:",
            "              %s: %s" % (effort, effort),
            "            compat:",
            "              supportsReasoningEffort: true",
            "              supportsDeveloperRole: false",
            "              supportsStore: false",
            "              maxTokensField: max_tokens",
            "- id: agent-default-model",
            "  config:",
            "    provider: gateway",
            '    model: "%s"' % model,
            "    reasoningEffort: %s" % effort,
            "- id: tool-web",
            "  config:",
            "    fetch: false",
            "- id: web-deepseek-api",
            "  disabled: true",
            "",
        ])

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        patch = shlex.quote(self._patch_yaml())
        await self.exec_as_agent(
            environment,
            command=f"mkdir -p {HOME} && printf '%s' {patch} > {PATCH}",
        )
        await self.exec_as_agent(
            environment,
            command=(
                f"export DSH_HOME={HOME}; "
                f"dsh --profile headless --patch {PATCH} --json "
                f"--approval-policy never -- {shlex.quote(instruction)} "
                f"> {STREAM} 2>&1 || true"
            ),
            env={"DSH_HOME": HOME, KEY_ENV: self._api_key or ""},
        )

    def parse_trajectory(self, *args: Any, **kwargs: Any) -> Any:
        """Run events are NDJSON of {type, phase, ...}; keep them verbatim."""
        try:
            raw = open(self.logs_dir / "dsh.jsonl", errors="replace").read()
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
