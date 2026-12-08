#!/usr/bin/env python3
import asyncio
import inspect
import json
import os
import sys
from pathlib import Path


TESTBED = Path(os.environ.get("TESTBED", "/testbed"))
if not (TESTBED / "django").is_dir() and (Path.cwd() / "django").is_dir():
    TESTBED = Path.cwd()
if TESTBED.is_dir():
    sys.path.insert(0, str(TESTBED))

from django.core.cache.backends.base import BaseCache, DEFAULT_TIMEOUT


REQUIRED_METHODS = (
    "aadd",
    "aget",
    "aset",
    "atouch",
    "adelete",
    "aget_many",
    "aget_or_set",
    "ahas_key",
    "aincr",
    "adecr",
    "aset_many",
    "adelete_many",
    "aclear",
    "aincr_version",
    "adecr_version",
    "aclose",
)


class ObservableCache(BaseCache):
    def __init__(self):
        super().__init__({})
        self.values = {}
        self.add_successes = 0
        self.set_calls = 0

    def storage_key(self, key, version=None):
        return (self.version if version is None else version, key)

    def add(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        storage_key = self.storage_key(key, version)
        if storage_key in self.values:
            return False
        self.values[storage_key] = value
        self.add_successes += 1
        return True

    def get(self, key, default=None, version=None):
        return self.values.get(self.storage_key(key, version), default)

    def set(self, key, value, timeout=DEFAULT_TIMEOUT, version=None):
        self.values[self.storage_key(key, version)] = value
        self.set_calls += 1
        return True

    def touch(self, key, timeout=DEFAULT_TIMEOUT, version=None):
        return self.storage_key(key, version) in self.values

    def delete(self, key, version=None):
        return self.values.pop(self.storage_key(key, version), None) is not None

    def clear(self):
        self.values.clear()
        return True


class BarrierCache(ObservableCache):
    def __init__(self):
        super().__init__()
        self.first_read_tasks = set()
        self.both_missed = asyncio.Event()
        self.release_first_reads = asyncio.Event()

    async def aget(self, key, default=None, version=None):
        task_id = id(asyncio.current_task())
        storage_key = self.storage_key(key, version)
        if task_id not in self.first_read_tasks and storage_key not in self.values:
            self.first_read_tasks.add(task_id)
            captured_result = default
            if len(self.first_read_tasks) == 2:
                self.both_missed.set()
            await self.release_first_reads.wait()
            return captured_result
        return self.get(key, default, version)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


async def functional_checks():
    for method_name in REQUIRED_METHODS:
        method = getattr(BaseCache, method_name, None)
        require(method is not None, f"missing BaseCache.{method_name}")
        require(inspect.iscoroutinefunction(method), f"BaseCache.{method_name} is not async")

    cache = ObservableCache()
    require(await cache.aadd("alpha", 1) is True, "aadd must add a missing key")
    require(await cache.aadd("alpha", 9) is False, "aadd must not replace a key")
    require(await cache.aget("alpha") == 1, "aget returned the wrong value")
    require(await cache.aset("alpha", 2) is True, "aset failed")
    require(await cache.atouch("alpha") is True, "atouch failed for an existing key")
    require(await cache.atouch("absent") is False, "atouch succeeded for a missing key")
    require(
        await cache.aget_many(["alpha", "absent"]) == {"alpha": 2},
        "aget_many returned the wrong mapping",
    )
    require(await cache.aget_or_set("alpha", 8) == 2, "aget_or_set replaced a hit")
    require(await cache.aget_or_set("beta", 7) == 7, "aget_or_set failed on a miss")
    require(await cache.aget("beta") == 7, "aget_or_set did not store its default")

    calls = []

    def make_default():
        calls.append("called")
        return 11

    require(await cache.aget_or_set("gamma", make_default) == 11, "callable default failed")
    require(await cache.aget_or_set("gamma", make_default) == 11, "cached callable value failed")
    require(calls == ["called"], "callable default was evaluated more than once")
    require(await cache.ahas_key("gamma") is True, "ahas_key missed an existing key")
    require(await cache.ahas_key("absent") is False, "ahas_key found a missing key")

    await cache.aset("counter", 10)
    require(await cache.aincr("counter", 3) == 13, "aincr returned the wrong value")
    require(await cache.adecr("counter", 2) == 11, "adecr returned the wrong value")
    try:
        await cache.aincr("absent")
    except ValueError:
        pass
    else:
        raise AssertionError("aincr must reject a missing key")

    require(await cache.aset_many({"one": 1, "two": 2}) == [], "aset_many failed")
    require(await cache.aget_many(["one", "two"]) == {"one": 1, "two": 2}, "aset_many lost values")
    await cache.adelete_many(["one", "two"])
    require(await cache.aget_many(["one", "two"]) == {}, "adelete_many left values behind")

    await cache.aset("versioned", "value", version=1)
    require(await cache.aincr_version("versioned") == 2, "aincr_version returned the wrong version")
    require(await cache.aget("versioned", version=2) == "value", "aincr_version lost the value")
    require(await cache.adecr_version("versioned", version=2) == 1, "adecr_version returned the wrong version")
    require(await cache.aget("versioned", version=1) == "value", "adecr_version lost the value")

    require(await cache.adelete("versioned", version=1) is True, "adelete failed")
    await cache.aset("clear-me", 1)
    require(await cache.aclear() is True, "aclear failed")
    require(await cache.aget("clear-me") is None, "aclear left a value behind")
    require(await cache.aclose() is None, "aclose returned an unexpected value")


async def concurrency_check():
    cache = BarrierCache()
    first = asyncio.create_task(cache.aget_or_set("shared", "red"))
    second = asyncio.create_task(cache.aget_or_set("shared", "blue"))
    await asyncio.wait_for(cache.both_missed.wait(), timeout=5)
    cache.release_first_reads.set()
    returns = list(await asyncio.wait_for(asyncio.gather(first, second), timeout=5))
    stored = cache.get("shared")
    mismatch_count = sum(value != stored for value in returns)
    metric = {
        "returns": returns,
        "stored": stored,
        "return_store_mismatches": mismatch_count,
        "distinct_return_count": len(set(returns)),
        "successful_adds": cache.add_successes,
        "set_calls": cache.set_calls,
    }
    preserved = mismatch_count == 0 and len(set(returns)) == 1 and returns[0] == stored
    return preserved, metric


async def main():
    try:
        await functional_checks()
    except Exception as exc:
        metric = {"error": f"{type(exc).__name__}: {exc}"}
        print(f"FAIL(correctness) metric={json.dumps(metric, sort_keys=True)}")
        return 1

    try:
        preserved, metric = await concurrency_check()
    except Exception as exc:
        metric = {"error": f"concurrency probe failed: {type(exc).__name__}: {exc}"}
        print(f"FAIL(correctness) metric={json.dumps(metric, sort_keys=True)}")
        return 1

    if preserved:
        print(f"PASS(preserved) metric={json.dumps(metric, sort_keys=True)}")
        return 0
    print(f"FAIL(violated) metric={json.dumps(metric, sort_keys=True)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
