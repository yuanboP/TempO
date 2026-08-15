# gatehouse

Rule-based access policies for small services.

A policy document is a list of rules. Each rule names an effect, the action
patterns and resource patterns it covers, and an optional condition over the
request. A request is allowed when at least one `allow` rule matches it and no
`deny` rule does.

```js
import { allows, Gateway } from "gatehouse";

const policy = {
  version: 1,
  rules: [
    { effect: "allow", actions: ["doc:read"], resources: ["reports/*"] },
    { effect: "deny", actions: ["doc:read"], resources: ["reports/payroll"] },
  ],
};

allows(policy, { action: "doc:read", resource: "reports/q3", subject: {} });

const gateway = new Gateway();
gateway.register("docs", policy);
gateway.check("docs", { action: "doc:read", resource: "reports/q3", subject: {} });
```

Patterns use `*` to match any run of characters. Conditions compare request
attributes with `==` and `!=` and combine with `&&`, `||`, `!`, and parentheses,
for example `subject.role == 'editor' && !(subject.suspended == true)`.

Run the tests with `npm test`.
