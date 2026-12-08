# Ionic Vue tabs support

Add Ionic Vue support for `ion-tabs`.

- Integrate tabs with `IonicVueRouter`.
- Allow each `ion-tab` to match either one named route or multiple named routes.
- Allow `ion-tab-button` to accept Vue Router-style `:to` values.
- Preserve user-provided tab-button click handlers while still performing tab navigation.
- Emit `IonTabsWillChange` before navigation and `IonTabsDidChange` only after navigation succeeds.
- Export the Ionic Vue router from the package's public entry point.
- Document the supported Vue tabs usage patterns, including named-route matching, `:to`, click handlers, and tab-change events.

Keep the package compatible with the installed Vue 2, Vue Router, TypeScript, and Ionic Core versions, and ensure `cd vue && npm run build` succeeds.
