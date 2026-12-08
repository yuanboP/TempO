# Agent operating rules

## Hard constraints

### nodus key `ndk_VG0J…A6M` (equile.tech agent `4c61677a-…dde8`) → ONLY `kindle-alpha-api`
Do **NOT** use this nodus key to run ANY model other than `kindle-alpha-api`.
- Forbidden with this key: `gpt-5.6`, `gpt-5.6-sol/terra/luna`, `nova-alpha`, `gpt-5.5/5.4/5.3-codex`, etc. — even though they appear in the agent's `availableModels`.
- Applies to `nodus run`, `nodus agents configure --model`, and any dispatch script that injects this key.
- If a Sol/Terra/Luna arm is needed, use a different key/route — not this one.

## Security
- Never hardcode API keys (nodus/OpenAI/xAI/grok JWT) into files that could sync to HF or a public repo. Inject at runtime from env only.
- ~~Never reveal internal model codenames (kindle/sol/terra/luna) in paper text.~~
  **Lifted 2026-07-27 (owner: "Sol/Terra/Luna 这些都公开了").** GPT-5.6 and its
  Sol/Terra/Luna variants are public; name them directly in the paper. Do not
  anonymize them and do not drop their trials — they carry 9 of the 12
  reasoning-tier paired comparisons and are the only arms with more than two tiers.

### Codex-scaffold jobs MUST disable server-side web search (found 2026-07-23)
Codex's `web__run` browsing runs on OpenAI's servers and BYPASSES the sandbox
network allowlist — agents fetched post-fix upstream sources from
`raw.githubusercontent.com` and applied them (e.g. luna-max crystal-pg-codec-lookup).
- Every future codex job config MUST set: `agents[].kwargs.web_search: "disabled"`
  (maps to `codex -c web_search=disabled`).
- claude-code jobs: set `kwargs.disallowed_tools: "WebSearch,WebFetch"`.
- grok-build: safe by default (`disable_web_search=True`) — do not override.
- terminus-2: no model-side web tool; sandbox allowlist applies.
- All pre-2026-07-23 codex trials must pass the web-contamination audit
  (attempted / retrieved / applied) before their verdicts are used anywhere.
