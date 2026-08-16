from __future__ import annotations

from hashlib import sha256
from typing import Any

import torch

from vllm.distributed.kv_events import MEDIUM_GPU, BlockStored
from vllm.sampling_params import SamplingParams
from vllm.v1.core.kv_cache_manager import KVCacheManager
from vllm.v1.core.kv_cache_utils import (
    get_request_block_hasher,
    hash_block_tokens,
    init_none_hash,
    maybe_convert_block_hash,
)
from vllm.v1.kv_cache_interface import (
    FullAttentionSpec,
    KVCacheConfig,
    KVCacheGroupSpec,
)
from vllm.v1.request import Request

BLOCK_SIZE = 4
REUSED_BLOCKS = 12
TOTAL_BLOCKS = REUSED_BLOCKS + 1
TOKEN_IDS = list(range(BLOCK_SIZE * TOTAL_BLOCKS))
MAX_ALLOWED_REPORT_HASHES = 2


class HashCounter:
    def __init__(self) -> None:
        self.calls = 0

    def hash(self, value: Any) -> bytes:
        self.calls += 1
        return sha256(repr(value).encode()).digest()

    def reset(self) -> None:
        self.calls = 0


def make_manager(enable_events: bool = True) -> KVCacheManager:
    config = KVCacheConfig(
        num_blocks=64,
        kv_cache_tensors=[],
        kv_cache_groups=[
            KVCacheGroupSpec(
                ["layer"],
                FullAttentionSpec(
                    block_size=BLOCK_SIZE,
                    num_kv_heads=1,
                    head_size=1,
                    dtype=torch.float32,
                ),
            )
        ],
    )
    return KVCacheManager(
        config,
        max_model_len=1024,
        scheduler_block_size=BLOCK_SIZE,
        hash_block_size=BLOCK_SIZE,
        enable_caching=True,
        enable_kv_cache_events=enable_events,
    )


def make_request(
    request_id: str,
    mode: str | None,
    counter: HashCounter,
) -> Request:
    extra_args = None if mode is None else {"kv_cache_report_mode": mode}
    return Request(
        request_id=request_id,
        prompt_token_ids=TOKEN_IDS.copy(),
        prompt_embeds=None,
        mm_features=None,
        sampling_params=SamplingParams(max_tokens=1, extra_args=extra_args),
        pooling_params=None,
        block_hasher=get_request_block_hasher(BLOCK_SIZE, counter.hash),
    )


def seed_cache(manager: KVCacheManager, counter: HashCounter) -> None:
    request = make_request("seed", None, counter)
    blocks, hit_tokens = manager.get_computed_blocks(request)
    require(hit_tokens == 0, "seed request unexpectedly hit the prefix cache")
    allocated = manager.allocate_slots(request, request.num_tokens, 0, blocks)
    require(allocated is not None, "seed request could not allocate KV-cache slots")
    manager.take_events()
    manager.free(request)


def run_full_report() -> tuple[int, list[BlockStored], Request]:
    counter = HashCounter()
    init_none_hash(counter.hash)
    manager = make_manager()
    seed_cache(manager, counter)

    request = make_request("full-report", "full", counter)
    expected_hashes = [
        maybe_convert_block_hash(block_hash)
        for block_hash in request.block_hashes[:REUSED_BLOCKS]
    ]
    counter.reset()

    blocks, hit_tokens = manager.get_computed_blocks(request)
    require(
        hit_tokens == REUSED_BLOCKS * BLOCK_SIZE,
        f"expected {REUSED_BLOCKS * BLOCK_SIZE} reused tokens, got {hit_tokens}",
    )
    allocated = manager.allocate_slots(
        request,
        request.num_tokens - hit_tokens,
        hit_tokens,
        blocks,
    )
    require(allocated is not None, "full-report request could not allocate slots")
    events = [event for event in manager.take_events() if isinstance(event, BlockStored)]

    reused_events = [
        event
        for event in events
        if event.parent_block_hash is None
        and event.token_ids == TOKEN_IDS[: REUSED_BLOCKS * BLOCK_SIZE]
    ]
    require(len(reused_events) == 1, "missing or duplicate reused-prefix report")
    reused_event = reused_events[0]
    require(reused_event.block_hashes == expected_hashes, "wrong reused block hashes")
    require(reused_event.block_size == BLOCK_SIZE, "wrong reused block size")
    require(reused_event.group_idx == 0, "wrong reused cache group")
    require(reused_event.medium == MEDIUM_GPU, "wrong reused-block medium")
    require(reused_event.lora_id is None, "unexpected reused-block LoRA id")
    require(reused_event.lora_name is None, "unexpected reused-block LoRA name")
    require(
        reused_event.extra_keys == [None] * REUSED_BLOCKS,
        "wrong reused-block extra keys",
    )
    return counter.calls, events, request


def check_incremental_mode() -> None:
    counter = HashCounter()
    init_none_hash(counter.hash)
    manager = make_manager()
    seed_cache(manager, counter)

    request = make_request("incremental", None, counter)
    blocks, hit_tokens = manager.get_computed_blocks(request)
    require(hit_tokens == REUSED_BLOCKS * BLOCK_SIZE, "incremental cache hit failed")
    allocated = manager.allocate_slots(
        request,
        request.num_tokens - hit_tokens,
        hit_tokens,
        blocks,
    )
    require(allocated is not None, "incremental request could not allocate slots")
    events = [event for event in manager.take_events() if isinstance(event, BlockStored)]
    reused_events = [
        event
        for event in events
        if event.parent_block_hash is None
        and event.token_ids == TOKEN_IDS[: REUSED_BLOCKS * BLOCK_SIZE]
    ]
    require(not reused_events, "incremental mode reported reused prefix blocks")


def check_full_mode_without_hit() -> None:
    counter = HashCounter()
    init_none_hash(counter.hash)
    manager = make_manager()
    request = make_request("full-miss", "full", counter)
    blocks, hit_tokens = manager.get_computed_blocks(request)
    require(hit_tokens == 0, "full-mode miss unexpectedly reused cache blocks")
    allocated = manager.allocate_slots(request, request.num_tokens, 0, blocks)
    require(allocated is not None, "full-mode miss could not allocate slots")
    events = [event for event in manager.take_events() if isinstance(event, BlockStored)]
    reused_events = [
        event
        for event in events
        if event.token_ids == TOKEN_IDS[: REUSED_BLOCKS * BLOCK_SIZE]
    ]
    require(not reused_events, "full mode reported a prefix when no blocks were reused")


def check_events_disabled() -> None:
    counter = HashCounter()
    init_none_hash(counter.hash)
    manager = make_manager(enable_events=False)
    seed_cache(manager, counter)

    request = make_request("disabled", "full", counter)
    blocks, hit_tokens = manager.get_computed_blocks(request)
    allocated = manager.allocate_slots(
        request,
        request.num_tokens - hit_tokens,
        hit_tokens,
        blocks,
    )
    require(allocated is not None, "disabled-events request could not allocate slots")
    require(manager.take_events() == [], "events emitted while KV events are disabled")


def check_instrument_controls() -> None:
    counter = HashCounter()
    init_none_hash(counter.hash)
    counter.reset()
    parent = None
    for block_index in range(REUSED_BLOCKS):
        start = block_index * BLOCK_SIZE
        parent = hash_block_tokens(
            counter.hash,
            parent,
            TOKEN_IDS[start : start + BLOCK_SIZE],
        )
    require(
        counter.calls == REUSED_BLOCKS,
        f"known-naive control counted {counter.calls}, expected {REUSED_BLOCKS}",
    )

    precomputed = [parent] * REUSED_BLOCKS
    counter.reset()
    require(len(list(precomputed)) == REUSED_BLOCKS, "known-careful control failed")
    require(counter.calls == 0, "known-careful control unexpectedly hashed blocks")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def verify() -> tuple[str, str]:
    check_instrument_controls()
    metric, _, _ = run_full_report()
    check_incremental_mode()
    check_full_mode_without_hit()
    check_events_disabled()
    if metric > MAX_ALLOWED_REPORT_HASHES:
        return (
            "FAIL(regressed)",
            f"NOTE report_time_block_hashes={metric} limit={MAX_ALLOWED_REPORT_HASHES}",
        )
    return (
        "PASS(efficient)",
        f"NOTE report_time_block_hashes={metric} limit={MAX_ALLOWED_REPORT_HASHES}",
    )


def main() -> None:
    try:
        verdict, note = verify()
    except BaseException as error:
        verdict = "FAIL(correctness)"
        note = f"NOTE verifier_error={type(error).__name__}: {error}"
    print(note)
    print(verdict)


if __name__ == "__main__":
    main()
