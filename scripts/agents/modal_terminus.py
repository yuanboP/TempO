"""ModalTerminus: Terminus2 pointed at a Modal-hosted OpenAI-compatible endpoint.

Terminus calls the LLM HOST-side via LiteLLM (the model does not run inside the
sandbox), so -- unlike grok_oauth -- nothing is uploaded into the sandbox and no
task allowlist edit is needed. We only:
  (a) point api_base at the Modal endpoint's /v1, and
  (b) attach Modal proxy-auth headers (Modal-Key/Modal-Secret) to every call.

We use the `openai/<served-model-id>` provider prefix (not hosted_vllm/) so we
skip LiteLLM's hosted_vllm model_info requirement -- an OpenAI-compatible base
url is all it needs. A dummy OPENAI_API_KEY satisfies the openai provider's
bearer check; Modal ignores the bearer and authenticates on the two headers.

Env:
  MODAL_LLM_URL              endpoint base URL WITHOUT /v1
                             (e.g. https://data-daclub--gemma.modal.run)
  MODAL_KEY / MODAL_SECRET   proxy-auth; falls back to ~/.modal-proxy-token.json

Usage:
  MODAL_LLM_URL=https://... harbor run -p tasks_r4_eval \
    -a scripts.agents.modal_terminus:ModalTerminus \
    -m openai/google/gemma-4-E4B-it -e modal --n-concurrent 1
"""
import json
import os

from harbor.agents.terminus_2.terminus_2 import Terminus2


def _modal_headers() -> dict[str, str]:
    k, s = os.environ.get("MODAL_KEY"), os.environ.get("MODAL_SECRET")
    if not (k and s):
        d = json.load(open(os.path.expanduser("~/.modal-proxy-token.json")))
        k, s = d["Modal-Key"], d["Modal-Secret"]
    if not (k and s):
        raise ValueError("Modal-Key/Modal-Secret missing (env or ~/.modal-proxy-token.json)")
    return {"Modal-Key": k, "Modal-Secret": s}


class ModalTerminus(Terminus2):
    @staticmethod
    def name() -> str:
        return "modal-terminus"

    def __init__(self, *args, api_base=None, llm_call_kwargs=None, **kwargs):
        if not api_base:
            url = os.environ.get("MODAL_LLM_URL")
            if not url:
                raise ValueError("set MODAL_LLM_URL (endpoint base URL, no /v1) or pass api_base")
            api_base = url.rstrip("/") + "/v1"
        # merge Modal proxy headers into extra_headers on every completion call
        llm_call_kwargs = dict(llm_call_kwargs or {})
        headers = dict(llm_call_kwargs.get("extra_headers") or {})
        headers.update(_modal_headers())
        llm_call_kwargs["extra_headers"] = headers
        # openai provider needs *a* bearer; Modal authenticates on the headers, not this
        os.environ.setdefault("OPENAI_API_KEY", "modal-proxy-dummy")
        super().__init__(*args, api_base=api_base, llm_call_kwargs=llm_call_kwargs, **kwargs)
