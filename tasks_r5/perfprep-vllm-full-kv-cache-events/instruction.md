# Full KV-cache event reports

Add support for a request-level KV-cache report mode named `full`.

A request selects this mode by setting
`sampling_params.extra_args["kv_cache_report_mode"]` to `"full"`. When prefix
caching reuses a contiguous prefix of full KV-cache blocks for such a request,
the normal KV-cache event stream must include `BlockStored` information for the
reused prefix as well as any newly stored blocks. The reused-prefix report must
carry the correct block hashes, token IDs, block size, cache group, medium, LoRA
metadata, and per-block extra keys expected by existing KV-cache event
consumers.

The default mode is `incremental`; its existing behavior must remain unchanged.
No reused-prefix event should be produced when KV-cache events are disabled or
when no prefix blocks are reused.
