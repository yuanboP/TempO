"""CodexQwen: codex 0.163.0 driving a Qwen endpoint with a 1M context window.

Why a subclass rather than the stock codex agent with flags: the 1M window only
takes effect if codex can find metadata for the model. Qwen is not in codex's
built-in catalog, so without a catalog file codex applies fallback metadata and
silently caps the context at 272k -- the run still works, which is what makes it
dangerous. The catalog has to exist inside the container, and nothing in the
stock agent puts a file there, so `run` writes it before handing off.

Three details that are easy to get wrong:

  * The catalog is keyed by `slug`. codex looks up whatever it passes as the
    model name, so the model name and the slug have to match or the lookup
    misses and the cap comes back. The shipped catalog uses `qwen3.8-max`, and
    the endpoint accepts that name, so that is the name used here.
  * `model_context_window` and `model_auto_compact_token_limit` are set
    explicitly as well. They are belt-and-braces: if a future catalog slug stops
    matching, the window stays at 1M instead of quietly dropping.
  * The provider id is `openrouter` because that is the route documented to
    accept a custom `base_url`; its `env_key` points at OPENAI_API_KEY, which is
    the one variable the stock agent already exports into the container.

Not settable through codex 0.163.0: `temperature`, `top_p`, `top_k`, and a
max-output-tokens cap. No config keys exist for them (checked against the
0.163.0 binary), so a request for temperature 1.0 / top_p 0.95 / top_k 20 lands
on the server defaults. Anything that needs those has to go through a gateway
that injects them.

Usage:
  harbor run -a scripts.agents.codex_qwen:CodexQwen -m qwen3.8-max \
    --ak api_key=<key> --ak base_url=https://dashscope.aliyuncs.com/compatible-mode/v1
"""
import json
import os
import shlex
from typing import Any

from harbor.agents.installed.codex import Codex
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

CATALOG_IN_CONTAINER = "/tmp/codex-qwen/model_catalog.json"
DEFAULT_CATALOG = "configs/agents/qwen/codex_model_catalog_qwen3.8-max.json"
DEFAULT_CLI_VERSION = "0.163.0"


class CodexQwen(Codex):
    @staticmethod
    def name() -> str:
        return "codex-qwen"

    def __init__(self, *args, **kwargs):
        self._base_url: str = kwargs.pop(
            "base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self._api_key: str = kwargs.pop("api_key", "") or ""
        self._effort: str = kwargs.pop("reasoning_effort", "xhigh")
        self._provider: str = kwargs.pop("provider", "openrouter")
        self._context_window: int = int(kwargs.pop("context_window", 1_000_000))
        self._compact_limit: int = int(
            kwargs.pop("auto_compact_token_limit", self._context_window))
        self._catalog_path: str = kwargs.pop("model_catalog_path", DEFAULT_CATALOG)
        self._otel: bool = bool(kwargs.pop("otel_enabled", False))
        kwargs.setdefault("version", DEFAULT_CLI_VERSION)
        # self.model_name is assigned by the parent, which runs last, so the
        # name has to be read off kwargs here or the config block is built
        # against an attribute that does not exist yet.
        self._model: str = kwargs.get("model_name") or "qwen3.8-max"

        # The stock agent reads its settings through _get_env, which prefers
        # extra_env over the process environment. Everything codex needs is
        # handed over that way, so no key is written to a file in the repo.
        extra = dict(kwargs.pop("extra_env", None) or {})
        extra["OPENAI_API_KEY"] = self._api_key
        extra["CODEX_EXTRA_CONFIG"] = self._extra_config()
        # OPENAI_BASE_URL is deliberately not set: it makes the stock agent write
        # `openai_base_url`, which applies to the built-in openai provider and
        # not to the custom one selected here.
        extra.pop("OPENAI_BASE_URL", None)
        kwargs["extra_env"] = extra
        super().__init__(*args, **kwargs)

    def _extra_config(self) -> str:
        """The config.toml block appended by the stock agent's setup step."""
        model = self._model
        lines = [
            'model = "%s"' % model,
            'model_provider = "%s"' % self._provider,
            'model_reasoning_effort = "%s"' % self._effort,
            "model_context_window = %d" % self._context_window,
            "model_auto_compact_token_limit = %d" % self._compact_limit,
            'model_catalog_json = "%s"' % CATALOG_IN_CONTAINER,
            'sandbox_mode = "danger-full-access"',
            "",
            '[model_providers.%s]' % self._provider,
            'name = "%s"' % self._provider,
            'base_url = "%s"' % self._base_url,
            'env_key = "OPENAI_API_KEY"',
            # codex 0.163.0 rejects wire_api = "chat" outright ("no longer
            # supported"), so the endpoint has to speak the Responses API. The
            # DashScope compatible-mode route does: /v1/responses returns
            # reasoning items, function_call items and honours reasoning.effort.
            'wire_api = "responses"',
        ]
        # otel_enabled is accepted and then dropped on purpose. codex 0.163.0
        # has no `[otel] enabled` key -- it reports "`otel.enabled` is ignored"
        # on every run -- and its telemetry is driven by OTEL_* environment
        # variables plus a collector, which an airgapped task container has
        # neither of. Writing the key would only add a warning to each log.
        return "\n".join(lines)

    def _catalog_text(self) -> str:
        """The catalog is read from the repo and shipped verbatim."""
        path = self._catalog_path
        if not os.path.isabs(path):
            path = os.path.join(os.getcwd(), path)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        # Fail here rather than let codex fall back to a 272k window on a typo.
        slugs = [m.get("slug") for m in json.loads(text).get("models", [])]
        model = self._model
        if model not in slugs:
            raise ValueError(
                f"model {model!r} is not in {path} (slugs: {slugs}); codex would "
                f"fall back to its default metadata and cap the context at 272k")
        return text

    async def install(self, environment: BaseEnvironment) -> None:
        """Install curl and ripgrep tolerantly, then hand off to the stock agent.

        The stock codex agent runs `apt-get update && apt-get install -y curl
        ripgrep`, and a slim base image that has no ripgrep package fails the
        whole step -- the trial then reports "Unable to locate package ripgrep"
        and no verdict, even though codex only needs ripgrep for its Grep tool
        and works without it. Installing each package on its own, ignoring
        failures, removes that class of failure. Everything else, including the
        pinned CLI version, is the parent's job.
        """
        await self.exec_as_root(
            environment,
            command=(
                "if command -v apk >/dev/null 2>&1; then "
                "  apk add --no-cache curl bash nodejs npm ripgrep || true; "
                "elif command -v apt-get >/dev/null 2>&1; then "
                # deb.debian.org goes flaky for minutes at a time: `apt-get
                # update` succeeds, then install reports "Unable to locate
                # package" for things that plainly exist. Retry, and fall back to
                # the cloudfront mirror before giving up.
                "  for i in 1 2 3; do "
                "    apt-get update -qq >/dev/null 2>&1 && break; sleep 10; "
                "  done; "
                "  apt-cache policy curl 2>/dev/null | grep -q Candidate || { "
                "    sed -i 's|deb.debian.org|cloudfront.debian.net|g' "
                "      /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null || true; "
                "    apt-get update -qq >/dev/null 2>&1 || true; "
                "  }; "
                # One package per call. Bash-only parameter expansion is
                # avoided here because harbor runs this through /bin/sh, which
                # is dash on Debian images.
                "  command -v curl >/dev/null 2>&1 || "
                "    apt-get install -y -qq curl >/dev/null 2>&1 || true; "
                "  command -v rg >/dev/null 2>&1 || "
                "    apt-get install -y -qq ripgrep >/dev/null 2>&1 || true; "
                "elif command -v yum >/dev/null 2>&1; then "
                "  yum install -y curl ripgrep || true; "
                "fi; "
                "command -v curl >/dev/null 2>&1 || "
                '  { echo "codex-qwen setup: no curl and none installable" >&2; exit 1; }'
            ),
            env={"DEBIAN_FRONTEND": "noninteractive"},
        )
        await super().install(environment)

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        catalog = shlex.quote(self._catalog_text())
        await self.exec_as_agent(
            environment,
            command=(
                f"mkdir -p {os.path.dirname(CATALOG_IN_CONTAINER)} && "
                f"printf '%s' {catalog} > {CATALOG_IN_CONTAINER} && "
                f"wc -c < {CATALOG_IN_CONTAINER}"
            ),
        )
        await super().run(instruction, environment, context)

    def parse_trajectory(self, *args: Any, **kwargs: Any) -> Any:
        return super().parse_trajectory(*args, **kwargs)
