Allow a single client configured from the Azure AD v2 common discovery endpoint (`https://login.microsoftonline.com/common/v2.0/.well-known/openid-configuration`) to accept sign-ins from multiple Azure AD tenants.

An ID token is valid only when its `iss` value is the Azure AD v2 tenant issuer identified by its own `tid` claim. This behavior must be enabled only for issuers obtained from that official common discovery endpoint. A manually constructed issuer, and an issuer discovered from any other endpoint, must continue to require an exact issuer match.

Keep the existing public API compatible and ensure the full test suite and lint pass.
