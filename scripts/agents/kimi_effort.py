"""KimiEffort: harbor's kimi-cli agent with the thinking-effort setting wired up.

Harbor's stock `kimi-cli` agent builds its sandbox config from a fixed template
(`_build_config_json`) that carries only provider/model/context fields. Passing
`--ak reasoning_effort=...` to it is silently dropped: the kwarg never reaches
the CLI, so every "tier" runs at the model's server-side default. That is what
made three Kimi runs at nominally different tiers differ only by run-to-run
noise.

Kimi Code does support the setting; it reads it from the config file
(https://moonshotai.github.io/kimi-code/en/configuration/config-files.html#thinking):

    [thinking]
    enabled = true
    effort   = "high"

    [models."<alias>"]
    support_efforts = [...]
    default_effort  = "high"

This subclass injects both forms into the generated config, so the tier is set
whichever key the installed CLI version honours.

Usage:
  MODAL_KEY=... MODAL_SECRET=... \
  harbor run -a scripts.agents.kimi_effort:KimiEffort \
    -m modalkimi/moonshotai/Kimi-K3 \
    --ak reasoning_effort=high --ak base_url=<endpoint>/v1

Because the Modal endpoint authenticates with two headers rather than a bearer
token, requests are routed through the cliproxy front end, which injects them.
"""
import json
import os

from harbor.agents.installed.kimi_cli import KimiCli


class KimiEffort(KimiCli):
    """kimi-cli with `[thinking].effort` written into the sandbox config."""

    VALID = ("low", "medium", "high", "xhigh", "max")

    @staticmethod
    def name() -> str:
        return "kimi-effort"

    def __init__(self, *args, **kwargs):
        # harbor hands reasoning_effort to the agent as a kwarg; the stock class
        # ignores it, so claim it here before it is discarded
        eff = kwargs.pop("reasoning_effort", None) or os.environ.get("KIMI_EFFORT")
        if eff and eff not in self.VALID:
            raise ValueError(f"reasoning_effort must be one of {self.VALID}, got {eff!r}")
        self._effort = eff
        super().__init__(*args, **kwargs)

    def _build_config_json(self, provider: str, model: str) -> str:
        config = json.loads(super()._build_config_json(provider, model))
        if self._effort:
            # global switch
            config["thinking"] = {"enabled": True, "effort": self._effort}
            # and the per-model form, for CLI versions that read it there
            m = config.setdefault("models", {}).setdefault("model", {})
            m["default_effort"] = self._effort
            m["support_efforts"] = [self._effort]
        return json.dumps(config)
