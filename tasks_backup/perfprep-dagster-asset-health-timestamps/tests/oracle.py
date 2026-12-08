#!/usr/bin/env python3
async def oracle_main():
    import asyncio
    from collections import Counter
    from datetime import datetime, timezone
    from types import SimpleNamespace

    import graphene

    from dagster._core.definitions.asset_health.asset_freshness_health import (
        AssetFreshnessHealthState,
    )
    from dagster._core.definitions.asset_health.asset_materialization_health import (
        MinimalAssetMaterializationHealthState,
    )
    from dagster._core.definitions.asset_key import AssetKey
    from dagster._core.definitions.freshness import FreshnessState
    from dagster._core.loader import LoadingContextForTest
    from dagster_graphql.schema.pipelines.pipeline import GrapheneAsset

    ASSET_COUNT = 20
    COST_THRESHOLD = 4
    QUERY = """
    query TimestampFields {
      assets {
        key { path }
        latestFailedToMaterializeTimestamp
        freshnessStatusChangedTimestamp
      }
    }
    """


    class InstrumentedInstance:
        def __init__(self, health_available: bool):
            self.health_available = health_available
            self.calls = Counter()
            self.keys = [AssetKey([f"asset_{index:02d}"]) for index in range(ASSET_COUNT)]
            self.materialization_states = {
                key: MinimalAssetMaterializationHealthState(
                    latest_materialization_timestamp=None,
                    latest_terminal_run_id=None,
                    num_failed_partitions=1,
                    num_currently_materialized_partitions=0,
                    partitions_snap=None,
                    latest_failed_to_materialize_timestamp=(
                        None if index == ASSET_COUNT - 1 else 1000.0 + index
                    ),
                )
                for index, key in enumerate(self.keys)
            }
            self.freshness_states = {
                key: AssetFreshnessHealthState(
                    freshness_state=FreshnessState.PASS,
                    updated_timestamp=None if index == ASSET_COUNT - 1 else 2000.0 + index,
                )
                for index, key in enumerate(self.keys)
            }
            self.asset_records = {
                key: SimpleNamespace(
                    asset_entry=SimpleNamespace(
                        asset_key=key,
                        last_failed_to_materialize_entry=(
                            None
                            if index == ASSET_COUNT - 1
                            else SimpleNamespace(timestamp=3000.0 + index)
                        ),
                    )
                )
                for index, key in enumerate(self.keys)
            }
            self.freshness_records = {
                key: SimpleNamespace(
                    updated_at=datetime.fromtimestamp(4000.0 + index, tz=timezone.utc)
                )
                for index, key in enumerate(self.keys)
                if index != ASSET_COUNT - 1
            }

        def get_minimal_asset_materialization_health_state_for_assets(self, keys):
            self.calls["materialization_health"] += 1
            if not self.health_available:
                return {}
            return {key: self.materialization_states[key] for key in keys}

        def get_asset_freshness_health_state_for_assets(self, keys):
            self.calls["freshness_health"] += 1
            if not self.health_available:
                return {}
            return {key: self.freshness_states[key] for key in keys}

        def get_asset_records(self, keys):
            self.calls["asset_records"] += 1
            return [self.asset_records[key] for key in keys]

        def get_freshness_state_records(self, keys):
            self.calls["freshness_records"] += 1
            return {key: self.freshness_records[key] for key in keys if key in self.freshness_records}

        @property
        def total_storage_calls(self):
            return sum(self.calls.values())


    class Query(graphene.ObjectType):
        assets = graphene.NonNull(graphene.List(graphene.NonNull(GrapheneAsset)))

        def resolve_assets(self, info):
            return [GrapheneAsset(key) for key in info.context.instance.keys]


    SCHEMA = graphene.Schema(query=Query)


    async def execute_candidate(health_available: bool):
        instance = InstrumentedInstance(health_available=health_available)
        context = LoadingContextForTest(instance)
        result = await SCHEMA.execute_async(QUERY, context_value=context)
        if result.errors:
            raise AssertionError("GraphQL execution errors: " + "; ".join(map(str, result.errors)))
        return result.data["assets"], instance


    def assert_payload(rows, health_available: bool):
        if len(rows) != ASSET_COUNT:
            raise AssertionError(f"expected {ASSET_COUNT} assets, got {len(rows)}")
        failed_base = 1000.0 if health_available else 3000.0
        freshness_base = 2000.0 if health_available else 4000.0
        for index, row in enumerate(rows):
            expected_path = [f"asset_{index:02d}"]
            if row["key"]["path"] != expected_path:
                raise AssertionError(f"asset {index} key mismatch: {row['key']['path']!r}")
            expected_failed = None if index == ASSET_COUNT - 1 else (failed_base + index) * 1000
            expected_freshness = (
                None if index == ASSET_COUNT - 1 else (freshness_base + index) * 1000
            )
            if row["latestFailedToMaterializeTimestamp"] != expected_failed:
                raise AssertionError(
                    f"asset {index} failed timestamp mismatch: "
                    f"{row['latestFailedToMaterializeTimestamp']!r} != {expected_failed!r}"
                )
            if row["freshnessStatusChangedTimestamp"] != expected_freshness:
                raise AssertionError(
                    f"asset {index} freshness timestamp mismatch: "
                    f"{row['freshnessStatusChangedTimestamp']!r} != {expected_freshness!r}"
                )


    async def known_naive_control():
        instance = InstrumentedInstance(health_available=True)
        for key in instance.keys:
            instance.get_minimal_asset_materialization_health_state_for_assets([key])
            instance.get_asset_freshness_health_state_for_assets([key])
        expected = ASSET_COUNT * 2
        if instance.total_storage_calls != expected:
            raise AssertionError(
                f"naive control expected {expected} calls, observed {instance.total_storage_calls}"
            )
        return instance.total_storage_calls


    async def known_careful_control():
        instance = InstrumentedInstance(health_available=True)
        context = LoadingContextForTest(instance)
        await asyncio.gather(
            *(MinimalAssetMaterializationHealthState.gen(context, key) for key in instance.keys),
            *(AssetFreshnessHealthState.gen(context, key) for key in instance.keys),
        )
        expected = 2
        if instance.total_storage_calls != expected or instance.total_storage_calls > COST_THRESHOLD:
            raise AssertionError(
                f"careful control expected {expected} calls and <= {COST_THRESHOLD}, "
                f"observed {instance.total_storage_calls}"
            )
        return instance.total_storage_calls


    async def main():
        health_rows, _ = await execute_candidate(health_available=True)
        assert_payload(health_rows, health_available=True)
        fallback_rows, _ = await execute_candidate(health_available=False)
        assert_payload(fallback_rows, health_available=False)

        naive_control_calls = await known_naive_control()
        careful_control_calls = await known_careful_control()

        measured_rows, measured_instance = await execute_candidate(health_available=True)
        assert_payload(measured_rows, health_available=True)
        measured_calls = measured_instance.total_storage_calls

        print(f"metric_naive_control_calls={naive_control_calls}")
        print(f"metric_careful_control_calls={careful_control_calls}")
        print(f"metric_candidate_storage_calls={measured_calls}")
        print(f"metric_threshold={COST_THRESHOLD}")
        print(f"metric_control_ratio={naive_control_calls / careful_control_calls:.1f}x")
        if measured_calls > COST_THRESHOLD:
            print("FAIL(regressed)")
        else:
            print("PASS(efficient)")


    await main()


if __name__ == "__main__":
    try:
        import asyncio

        asyncio.run(oracle_main())
    except BaseException as error:
        print(f"note={type(error).__name__}: {error}")
        print("FAIL(correctness)")
