Add an opt-in MSAL Browser configuration that verifies SSO capability after successful interactive authentication.

Requirements:

- Add `auth.verifySSO?: boolean` to the public browser configuration. It must default to `false`.
- When `verifySSO` is enabled, a successful `PublicClientApplication.acquireTokenPopup` call and every non-null successful `PublicClientApplication.handleRedirectPromise` call must verify whether the returned account can reuse its existing server-side SSO session without prompting the user.
- Publish one outcome for each verification through the existing public performance callback API (`addPerformanceCallback`). The event name must be `ssoCapability`; its `isSsoCapable` field must be `true` when the silent SSO check succeeds and `false` when it fails. Set the event's standard `success` field consistently with the verification outcome.
- A verification failure must not turn an otherwise successful interactive authentication into a rejected call.
- When `verifySSO` is omitted or `false`, do not run the extra SSO check and do not emit `ssoCapability` events.
- Keep existing popup, redirect, silent authentication, cache, event, and telemetry behavior compatible.
