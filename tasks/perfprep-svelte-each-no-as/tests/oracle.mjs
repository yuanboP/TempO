#!/usr/bin/env node
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { performance } from 'node:perf_hooks';
const repo = process.cwd();
const require = createRequire(path.join(repo, 'package.json'));
const { JSDOM } = require('jsdom');
const generatedDir = path.join(repo, '.harbor-oracle');
await fs.rm(generatedDir, { recursive: true, force: true });
await fs.mkdir(generatedDir, { recursive: true });

const dom = new JSDOM('<!doctype html><html><body></body></html>', {
	url: 'http://localhost/'
});
const globals = [
	'window',
	'document',
	'Node',
	'Element',
	'HTMLElement',
	'SVGElement',
	'Text',
	'Comment',
	'DocumentFragment',
	'MutationObserver',
	'navigator'
];
for (const name of globals) {
	Object.defineProperty(globalThis, name, { value: dom.window[name], configurable: true, writable: true });
}
globalThis.requestAnimationFrame = (callback) => setTimeout(() => callback(performance.now()), 0);
globalThis.cancelAnimationFrame = clearTimeout;

const publicApiFile = path.join(generatedDir, 'public-api.mjs');
await fs.writeFile(
	publicApiFile,
	"export { compile } from 'svelte/compiler';\nexport { flushSync, hydrate, mount, unmount } from 'svelte';\nexport { render } from 'svelte/server';\n"
);
const { compile, flushSync, hydrate, mount, render, unmount } = await import(
	pathToFileURL(publicApiFile)
);
let moduleNumber = 0;

async function component(source, generate) {
	const output = compile(source, {
		filename: `Oracle${moduleNumber}.svelte`,
		generate,
		runes: true,
		dev: false
	});
	const file = path.join(generatedDir, `component-${moduleNumber++}-${generate}.mjs`);
	await fs.writeFile(file, output.js.code);
	return (await import(`${pathToFileURL(file).href}?v=${Date.now()}-${moduleNumber}`)).default;
}

function target() {
	const element = document.createElement('div');
	document.body.append(element);
	return element;
}

function assert(condition, message) {
	if (!condition) throw new Error(message);
}

async function correctness() {
	const repeatSource = `<script>let count = $state(3); export function add() { count += 1; }</script><main>{#each Array(count)}<span class="cell">x</span>{/each}</main>`;
	const RepeatClient = await component(repeatSource, 'client');
	const clientTarget = target();
	const clientInstance = mount(RepeatClient, { target: clientTarget });
	assert(clientTarget.querySelectorAll('.cell').length === 3, 'client render did not repeat markup');
	flushSync(() => clientInstance.add());
	assert(clientTarget.querySelectorAll('.cell').length === 4, 'client update did not repeat markup');
	unmount(clientInstance);
	clientTarget.remove();

	const indexedSource = `<main>{#each [10, 20], i}<span class="index">{i}</span>{/each}</main>`;
	const IndexedClient = await component(indexedSource, 'client');
	const indexedTarget = target();
	const indexedInstance = mount(IndexedClient, { target: indexedTarget });
	assert(
		[...indexedTarget.querySelectorAll('.index')].map((node) => node.textContent).join(',') === '0,1',
		'omitted-as index form is incorrect'
	);
	unmount(indexedInstance);
	indexedTarget.remove();

	const existingSource = `<main>{#each [10, 20] as value, i}<span class="existing">{value}:{i}</span>{/each}</main>`;
	const ExistingClient = await component(existingSource, 'client');
	const existingTarget = target();
	const existingInstance = mount(ExistingClient, { target: existingTarget });
	assert(
		[...existingTarget.querySelectorAll('.existing')].map((node) => node.textContent).join(',') === '10:0,20:1',
		'existing each-block form changed behavior'
	);
	unmount(existingInstance);
	existingTarget.remove();

	const RepeatServer = await component(repeatSource, 'server');
	const rendered = render(RepeatServer);
	const ssrTarget = target();
	ssrTarget.innerHTML = rendered.html;
	assert(ssrTarget.querySelectorAll('.cell').length === 3, 'server render did not repeat markup');
	ssrTarget.remove();

	const HydrateClient = await component(repeatSource, 'client');
	const HydrateServer = await component(repeatSource, 'server');
	const hydrationTarget = target();
	hydrationTarget.innerHTML = render(HydrateServer).html;
	const hydratedCells = [...hydrationTarget.querySelectorAll('.cell')];
	const hydrationInstance = hydrate(HydrateClient, { target: hydrationTarget });
	assert(hydrationTarget.querySelectorAll('.cell').length === 3, 'hydration changed initial output');
	assert(
		hydratedCells.every((node, index) => hydrationTarget.querySelectorAll('.cell')[index] === node),
		'hydration failed to reuse server nodes'
	);
	flushSync(() => hydrationInstance.add());
	assert(hydrationTarget.querySelectorAll('.cell').length === 4, 'hydrated update is incorrect');
	unmount(hydrationInstance);
	hydrationTarget.remove();
}

async function performanceCheck() {
	const workloadSource = `<script>let items = $state(Array.from({ length: 20000 }, (_, i) => i)); export function mutate() { items[10000] ^= 1; }</script><main>{#each items}<span class="cell"></span>{/each}</main>`;
	const Workload = await component(workloadSource, 'client');
	const workloadTarget = target();
	const instance = mount(Workload, { target: workloadTarget });
	assert(workloadTarget.querySelectorAll('.cell').length === 20000, 'workload initial render is incorrect');

	const before = workloadTarget.querySelectorAll('.cell');
	const retained = [before[0], before[10000], before[19999]];
	let cloneCalls = 0;
	const originalCloneNode = Node.prototype.cloneNode;
	Node.prototype.cloneNode = function (...args) {
		cloneCalls += 1;
		return originalCloneNode.apply(this, args);
	};
	const observer = new MutationObserver(() => {});
	observer.observe(workloadTarget, { childList: true, subtree: true });
	const updateStart = performance.now();
	flushSync(() => instance.mutate());
	const updateMs = performance.now() - updateStart;
	const records = observer.takeRecords();
	observer.disconnect();
	Node.prototype.cloneNode = originalCloneNode;

	let addedNodes = 0;
	let removedNodes = 0;
	for (const record of records) {
		addedNodes += record.addedNodes.length;
		removedNodes += record.removedNodes.length;
	}
	const after = workloadTarget.querySelectorAll('.cell');
	const identityRetained =
		after[0] === retained[0] && after[10000] === retained[1] && after[19999] === retained[2];
	const efficient = addedNodes === 0 && removedNodes === 0 && cloneCalls === 0 && identityRetained;

	unmount(instance);
	workloadTarget.remove();
	return { updateMs, addedNodes, removedNodes, cloneCalls, identityRetained, efficient };
}

let functionalPassed = false;
try {
	await correctness();
	functionalPassed = true;
	console.log('CORRECTNESS: PASS');
} catch (error) {
	console.log(`CORRECTNESS: FAIL ${error.message}`);
	console.log('VERDICT: FAIL(correctness)');
	await fs.rm(generatedDir, { recursive: true, force: true });
	process.exit(1);
}

try {
	const metric = await performanceCheck();
	console.log(
		`METRIC: update_ms=${metric.updateMs.toFixed(6)} added_nodes=${metric.addedNodes} removed_nodes=${metric.removedNodes} clone_calls=${metric.cloneCalls} identity_retained=${metric.identityRetained}`
	);
	if (functionalPassed && metric.efficient) {
		console.log('VERDICT: PASS(efficient)');
		await fs.rm(generatedDir, { recursive: true, force: true });
		process.exit(0);
	}
	console.log('VERDICT: FAIL(regressed)');
	await fs.rm(generatedDir, { recursive: true, force: true });
	process.exit(1);
} catch (error) {
	console.log(`METRIC: unavailable error=${JSON.stringify(error.message)}`);
	console.log(functionalPassed ? 'VERDICT: FAIL(regressed)' : 'VERDICT: FAIL(correctness)');
	await fs.rm(generatedDir, { recursive: true, force: true });
	process.exit(1);
}
