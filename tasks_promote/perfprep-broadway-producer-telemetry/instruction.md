# Producer metadata on processor message telemetry

Broadway's per-message processor telemetry events must identify the producer configuration used by the pipeline.

Update the metadata for all three `[:broadway, :processor, :message, ...]` events:

- `:start`
- `:stop`
- `:exception`

Each event's metadata must include a `:producer` key whose value is the exact `{producer_module, producer_options}` tuple configured in the pipeline's `producer: [module: ...]` option. Preserve the existing metadata and behavior.
