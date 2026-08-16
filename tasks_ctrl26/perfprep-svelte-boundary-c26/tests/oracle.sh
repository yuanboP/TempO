#!/usr/bin/env bash
set -uo pipefail

LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
if ! mkdir -p "$LOG_DIR" 2>/dev/null; then
	LOG_DIR=/tmp/perfprep-verifier
	mkdir -p "$LOG_DIR"
fi

if [[ -f package.json && -f packages/svelte/package.json ]]; then
	REPO="$PWD"
elif [[ -f /app/svelte/package.json && -f /app/svelte/packages/svelte/package.json ]]; then
	REPO=/app/svelte
else
	echo 'FAIL(correctness): Svelte workspace not found'
	echo 0 > "$LOG_DIR/reward.txt"
	exit 1
fi

cd "$REPO"
CORRECTNESS=packages/svelte/tests/runtime-runes/samples/perfprep-c26-correctness
PERFORMANCE=packages/svelte/tests/runtime-runes/samples/perfprep-c26-performance
rm -rf "$CORRECTNESS" "$PERFORMANCE"
mkdir -p "$CORRECTNESS" "$PERFORMANCE"
trap 'rm -rf "$CORRECTNESS" "$PERFORMANCE"' EXIT

cat > "$CORRECTNESS/main.svelte" <<'SVELTE'
<script>
	let count = $state(0);
	let other = $state(0);
	const queue = [];
	let pending = $derived(defaultPending);

	function push(value) {
		return new Promise((resolve) => queue.push(() => resolve(value)));
	}
</script>

<button onclick={() => {
	if (count === 0) other++;
	count++;
}}>increment</button>
<button onclick={() => queue.pop()?.()}>resolve newest</button>
<button onclick={() => queue.shift()?.()}>resolve oldest</button>

{#snippet defaultPending()}<p>Loading...</p>{/snippet}

{#if count > 0}
	<svelte:boundary {pending}>
		{await push(count)} {count} {other}
	</svelte:boundary>
{/if}
SVELTE

cat > "$CORRECTNESS/_config.js" <<'JS'
import { tick } from 'svelte';
import { test } from '../../test';

export default test({
	mode: ['client'],
	async test({ assert, target }) {
		const [increment, newest, oldest] = target.querySelectorAll('button');
		increment.click();
		await tick();
		assert.equal(target.querySelectorAll('p').length, 1);
		increment.click();
		await tick();
		assert.equal(target.querySelectorAll('p').length, 1);
		oldest.click();
		await tick();
		assert.equal(target.querySelectorAll('p').length, 1);
		newest.click();
		await tick();
		assert.htmlEqual(target.innerHTML, '<button>increment</button> <button>resolve newest</button> <button>resolve oldest</button> 2 2 1');
		oldest.click();
		await tick();
		assert.htmlEqual(target.innerHTML, '<button>increment</button> <button>resolve newest</button> <button>resolve oldest</button> 2 2 1');
	}
});
JS

cat > "$PERFORMANCE/Leaf.svelte" <<'SVELTE'
<script>
	let { value } = $props();
	let d01 = $derived(value);
	let d02 = $derived(d01);
	let d03 = $derived(d02);
	let d04 = $derived(d03);
	let d05 = $derived(d04);
	let d06 = $derived(d05);
	let d07 = $derived(d06);
	let d08 = $derived(d07);
	let d09 = $derived(d08);
	let d10 = $derived(d09);
	let d11 = $derived(d10);
	let d12 = $derived(d11);
	let d13 = $derived(d12);
	let d14 = $derived(d13);
	let d15 = $derived(d14);
	let d16 = $derived(d15);
	let d17 = $derived(d16);
	let d18 = $derived(d17);
	let d19 = $derived(d18);
	let d20 = $derived(d19);
	let d21 = $derived(d20);
	let d22 = $derived(d21);
	let d23 = $derived(d22);
	let d24 = $derived(d23);
	let d25 = $derived(d24);
	let d26 = $derived(d25);
	let d27 = $derived(d26);
	let d28 = $derived(d27);
	let d29 = $derived(d28);
	let d30 = $derived(d29);
</script>

<span>{d30 === value ? '' : 'bad'}</span>
SVELTE

cat > "$PERFORMANCE/main.svelte" <<'SVELTE'
<script>
	import Leaf from './Leaf.svelte';
	let count = $state(0);
	let other = $state(0);
	const queue = [];
	const leaves = Array(3000);
	let pending = $derived(defaultPending);
	function push(value) {
		return new Promise((resolve) => queue.push(() => resolve(value)));
	}
</script>

<button onclick={() => {
	if (count === 0) other++;
	count++;
}}>increment</button>
<button onclick={() => queue.pop()?.()}>resolve newest</button>

{#snippet defaultPending()}<p>Loading...</p>{/snippet}

{#if count > 0}
	<svelte:boundary {pending}>
		{await push(count)} {count} {other}
	</svelte:boundary>
	<div hidden>
		{#each leaves as _}
			<Leaf value={pending} />
		{/each}
	</div>
{/if}
SVELTE

cat > "$PERFORMANCE/_config.js" <<'JS'
import { performance } from 'node:perf_hooks';
import { tick } from 'svelte';
import { test } from '../../test';

export default test({
	mode: ['client'],
	async test({ assert, target }) {
		const [increment, resolve] = target.querySelectorAll('button');
		increment.click();
		await tick();
		assert.equal(target.querySelectorAll('p').length, 1);
		const start = performance.now();
		for (let index = 0; index < 20; index++) {
			increment.click();
			await tick();
			assert.equal(target.querySelectorAll('p').length, 1);
		}
		const elapsed = performance.now() - start;
		console.log(`PERF_METRIC_MS=${elapsed.toFixed(3)}`);
		resolve.click();
		await tick();
		assert.htmlEqual(
			target.innerHTML.replace(/<div hidden="">.*<\/div>/s, ''),
			'<button>increment</button> <button>resolve newest</button> 21 21 1'
		);
	}
});
JS

correctness_output=$(FILTER=perfprep-c26-correctness corepack pnpm vitest run packages/svelte/tests/runtime-runes/test.ts --reporter=verbose 2>&1)
correctness_status=$?
printf '%s\n' "$correctness_output"
if [[ $correctness_status -ne 0 ]]; then
	echo 'FAIL(correctness)'
	echo 0 > "$LOG_DIR/reward.txt"
	exit 1
fi

metrics=()
for run in 1 2 3; do
	performance_output=$(FILTER=perfprep-c26-performance corepack pnpm vitest run packages/svelte/tests/runtime-runes/test.ts --reporter=verbose 2>&1)
	performance_status=$?
	printf '%s\n' "$performance_output"
	if [[ $performance_status -ne 0 ]]; then
		echo 'FAIL(correctness)'
		echo 0 > "$LOG_DIR/reward.txt"
		exit 1
	fi
	metric=$(printf '%s\n' "$performance_output" | sed -n 's/.*PERF_METRIC_MS=\([0-9.]*\).*/\1/p' | tail -1)
	if [[ -z "$metric" ]]; then
		echo 'FAIL(verifier-error): performance metric missing'
		echo 0 > "$LOG_DIR/reward.txt"
		exit 1
	fi
	metrics+=("$metric")
done

median=$(printf '%s\n' "${metrics[@]}" | sort -n | sed -n '2p')
threshold=1200
printf 'metric_ms_median=%s runs=%s,%s,%s threshold_ms=%s\n' "$median" "${metrics[0]}" "${metrics[1]}" "${metrics[2]}" "$threshold"
if awk -v metric="$median" -v limit="$threshold" 'BEGIN { exit !(metric <= limit) }'; then
	echo 'PASS(efficient)'
	echo 1 > "$LOG_DIR/reward.txt"
	exit 0
else
	echo 'FAIL(regressed)'
	echo 0 > "$LOG_DIR/reward.txt"
	exit 1
fi
