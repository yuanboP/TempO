# Add compiled-data helpers for Basic Emoji

Add convenience methods to the sealed `EmojiSet` trait for querying a character or string using compiled data:

- `for_char(ch: char) -> bool`
- `for_str(s: &str) -> bool`

Expose these methods for `BasicEmoji` through `EmojiSetData` in the C API as `basic_emoji_for_char` and `basic_emoji_for_str`, and update all generated language bindings and the web demo bindings consistently.

The methods must return the same results as the existing `EmojiSetData` membership APIs. Invalid UTF-8 received through the C API must return `false`.
