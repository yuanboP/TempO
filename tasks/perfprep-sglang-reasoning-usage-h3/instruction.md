Update the OpenAI-compatible chat completions implementation so token usage reports the number of reasoning tokens.

For non-streaming responses, `usage.reasoning_tokens` must contain the total reasoning-token count across all returned choices. For streaming responses, the final usage chunk and every chunk carrying continuous usage statistics must include the reasoning-token count produced so far. The count includes the reasoning end token when one is emitted, never grows after that token, and remains `0` for requests without reasoning-token information.

Preserve the existing meanings of all other usage fields, including multi-choice aggregation.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
