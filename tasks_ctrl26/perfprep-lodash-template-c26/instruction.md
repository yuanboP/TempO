Update lodash's `_.template` implementation to prevent malicious names in the `imports` option from injecting code when templates are compiled.

Invalid own import names must be rejected without executing any text contained in the name. Invalid own import names must cause `_.template` to throw an error before any text in the name is evaluated. Only own enumerable properties supplied through `imports` may become template imports; inherited properties must be ignored, including an `imports` property inherited by the options object. Preserve existing behavior for valid own imports and default template imports.

Work in `/workspace/lodash`.
