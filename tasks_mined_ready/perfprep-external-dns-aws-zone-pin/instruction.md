Add support for the annotation `external-dns.alpha.kubernetes.io/aws-hosted-zone-id` in the AWS Route53 provider.

When an endpoint has the corresponding provider-specific property `aws/hosted-zone-id`, its create, update, or delete operation must be sent only to that hosted zone. This allows records to be placed correctly when multiple suitable Route53 hosted zones overlap or share the same DNS name.

Required behavior:

- Accept both a bare hosted zone ID such as `Z1234567890ABC` and the Route53 form `/hostedzone/Z1234567890ABC`.
- Apply a pinned endpoint only when the requested zone is among the provider's configured zones and is suitable for the endpoint's DNS name.
- Skip a pinned endpoint when its requested zone is unavailable or unsuitable; do not fan it out to another matching zone.
- Preserve the existing behavior for endpoints without this annotation, including fan-out to all suitable overlapping zones.
- Keep this annotation distinct from `external-dns.kubernetes.io/aws-target-hosted-zone`, which controls an alias target rather than record placement.

Update the implementation, tests, and AWS documentation as appropriate.
