Add IONOS service discovery support to the `ScrapeConfig` API and Prometheus configuration generation.

Introduce `IonosSDConfigs []IonosSDConfig` on `ScrapeConfigSpec` with JSON field `ionosSDConfigs`. Each `IonosSDConfig` must support:

- required `datacenterID`
- optional `port` in the range 0 through 65535
- optional `refreshInterval`
- required safe `authorization`
- inline proxy configuration
- optional safe TLS configuration
- optional `followRedirects`
- optional `enableHTTP2`

During `ScrapeConfig` selection, reject IONOS configurations for Prometheus versions older than 2.36.0 and reject invalid referenced authorization, proxy, or TLS assets consistently with the existing service-discovery integrations.

Generate Prometheus `ionos_sd_configs` entries using the corresponding keys `datacenter_id`, `port`, `refresh_interval`, `authorization`, proxy settings, `tls_config`, `follow_redirects`, and `enable_http2`. Preserve existing behavior for all other `ScrapeConfig` fields and service-discovery types.
