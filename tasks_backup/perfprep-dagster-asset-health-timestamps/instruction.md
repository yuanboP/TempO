Update the Dagster GraphQL `Asset` fields `latestFailedToMaterializeTimestamp` and `freshnessStatusChangedTimestamp` so that each returns the timestamp from the corresponding newer asset-health state when that state is available.

For `latestFailedToMaterializeTimestamp`, use the minimal asset materialization health state's latest failed-to-materialize timestamp. For `freshnessStatusChangedTimestamp`, use the asset freshness health state's updated timestamp.

If the corresponding asset-health state is unavailable, preserve the existing legacy behavior for that field. Continue returning GraphQL timestamps in milliseconds and `null` when no timestamp exists.
