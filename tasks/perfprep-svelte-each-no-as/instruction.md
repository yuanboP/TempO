Allow an each block to omit the `as` clause when its body only needs to repeat markup.

For example, this must be valid:

```svelte
{#each Array(8)}
	<div class="cell"></div>
{/each}
```

Support the omitted-`as` form in client rendering, server rendering, and hydration. Also support an index after the expression, such as `{#each values, i}`, and keep all existing each-block forms behaving unchanged.
