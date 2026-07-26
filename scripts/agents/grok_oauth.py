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


class GrokOAuth(GrokBuild):
    _REMOTE_TMP_AUTH = "/tmp/grok-oauth-auth.json"

    @staticmethod
    def name() -> str:
        return "grok-oauth"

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
        await super().run(instruction, environment, context)
