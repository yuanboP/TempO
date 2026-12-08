#!/usr/bin/env python3
from pathlib import Path

path = Path("python_modules/dagster-graphql/dagster_graphql/schema/pipelines/pipeline.py")
source = path.read_text()
source = source.replace(
    "import graphene\n",
    "import graphene\nfrom dagster._core.definitions.asset_health.asset_freshness_health import AssetFreshnessHealthState\n",
    1,
)
old = '''    async def resolve_latestFailedToMaterializeTimestamp(
        self, graphene_info: ResolveInfo
    ) -> Optional[float]:
        record = await AssetRecord.gen(graphene_info.context, self._asset_key)
        latest_failed_to_materialize_event = (
            record.asset_entry.last_failed_to_materialize_entry if record else None
        )
        return (
            latest_failed_to_materialize_event.timestamp
            * 1000  # FE prefers timestamp in milliseconds
            if latest_failed_to_materialize_event
            else None
        )

    def resolve_freshnessStatusChangedTimestamp(
        self, graphene_info: ResolveInfo
    ) -> Optional[float]:
        freshness_state_record = graphene_info.context.instance.get_freshness_state_records(
            [self._asset_key]
        ).get(self._asset_key)
        if freshness_state_record is not None:
            return (
                freshness_state_record.updated_at.timestamp() * 1000
            )  # FE prefers timestamp in milliseconds
'''
new = '''    async def resolve_latestFailedToMaterializeTimestamp(
        self, graphene_info: ResolveInfo
    ) -> Optional[float]:
        materialization_state = graphene_info.context.instance.get_minimal_asset_materialization_health_state_for_assets(
            [self._asset_key]
        ).get(self._asset_key)
        if materialization_state is not None:
            ts = materialization_state.latest_failed_to_materialize_timestamp
        else:
            record = await AssetRecord.gen(graphene_info.context, self._asset_key)
            latest_failed_to_materialize_event = (
                record.asset_entry.last_failed_to_materialize_entry if record else None
            )
            ts = (
                latest_failed_to_materialize_event.timestamp
                if latest_failed_to_materialize_event
                else None
            )

        return ts * 1000 if ts else None

    def resolve_freshnessStatusChangedTimestamp(
        self, graphene_info: ResolveInfo
    ) -> Optional[float]:
        freshness_state = graphene_info.context.instance.get_asset_freshness_health_state_for_assets(
            [self._asset_key]
        ).get(self._asset_key)
        if freshness_state is not None:
            ts = freshness_state.updated_timestamp
        else:
            freshness_state_record = graphene_info.context.instance.get_freshness_state_records(
                [self._asset_key]
            ).get(self._asset_key)
            ts = freshness_state_record.updated_at.timestamp() if freshness_state_record else None

        return ts * 1000 if ts else None
'''
if old not in source:
    raise SystemExit("expected pre-change resolver block not found")
path.write_text(source.replace(old, new, 1))
