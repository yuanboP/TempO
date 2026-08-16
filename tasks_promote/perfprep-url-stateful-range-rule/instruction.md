Extend Boost.URL's grammar range support so a range can retain a caller-supplied range rule type.

Add the following public API in `boost::urls::grammar`:

- `is_range_rule<RangeRule>`, a trait that accepts a type with a nested `value_type` and const `first(char const*&, char const*)` and `next(char const*&, char const*)` operations returning `boost::system::result<value_type>`.
- When concepts are enabled, `RangeRule`, the corresponding C++20 concept.
- `any_rule<T>`, a copyable and movable type-erased range rule exposing `first` and `next`.
- `range<T, RangeRule = any_rule<T>>`, preserving existing source compatibility for `range<T>`.

A `range<T, RangeRule>` must retain its supplied rule across construction, copying, moving, and assignment, and iteration must use that retained rule. Existing `range_rule(...)` parsing, range values, size, source view, and iterator behavior must continue to work.
