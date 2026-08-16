#!/usr/bin/env node
'use strict'

const assert = require('assert')
const path = require('path')
const { spawnSync } = require('child_process')

const BUILD_TIMEOUT_MS = 240000

function errorText(error) {
    return error && error.message ? error.message : String(error)
}

function createKeyCallCounter() {
    let count = 0

    return {
        key(element) {
            if (process.env.ORACLE_BREAK_KEY_COUNTER !== '1') count++

            return element.getAttribute('data-key')
        },
        value() {
            return count
        },
    }
}

function runKeyCounterCalibration(document) {
    let counter = createKeyCallCounter()
    let source = Array.from({ length: 3 }, (_, index) => {
        let element = document.createElement('div')
        element.setAttribute('data-key', String(index))
        return element
    })

    for (let target of source.slice().reverse()) {
        let targetKey = counter.key(target)

        for (let candidate of source) {
            if (counter.key(candidate) === targetKey) break
        }
    }

    if (counter.value() !== 9) {
        throw new Error(`key-call counter calibration failed: expected 9 calls, observed ${counter.value()}`)
    }
}

function installDom(repoRoot, html = '<!doctype html><html><body></body></html>') {
    const { JSDOM } = require(require.resolve('jsdom', { paths: [repoRoot] }))
    const dom = new JSDOM(html)

    global.window = dom.window
    global.document = dom.window.document
    global.Element = dom.window.Element
    global.Node = dom.window.Node
    global.HTMLElement = dom.window.HTMLElement

    return dom
}

function nodesBetween(startMarker, endMarker) {
    let nodes = []
    let current = startMarker.nextSibling

    while (current && current !== endMarker) {
        nodes.push(current)
        current = current.nextSibling
    }

    return nodes
}

function elementsBetween(startMarker, endMarker) {
    return nodesBetween(startMarker, endMarker).filter(node => node.nodeType === 1)
}

function makeRange(document, html) {
    let root = document.createElement('main')
    let before = document.createElement('p')
    let after = document.createElement('p')
    let startMarker = document.createComment('range-start')
    let endMarker = document.createComment('range-end')
    let template = document.createElement('template')

    before.id = 'before'
    before.textContent = 'before'
    after.id = 'after'
    after.textContent = 'after'
    template.innerHTML = html

    root.append(before, startMarker, template.content, endMarker, after)
    document.body.appendChild(root)

    return { root, before, after, startMarker, endMarker }
}

function loadPublicApi(repoRoot) {
    let modulePath = path.join(repoRoot, 'packages/morph/dist/module.cjs.js')
    let morphPlugin = require(modulePath)
    let Alpine = {}

    assert.strictEqual(typeof morphPlugin.default, 'function', 'Morph plugin default export is missing')
    morphPlugin.default(Alpine)
    assert.strictEqual(typeof Alpine.morphBetween, 'function', 'Alpine.morphBetween is not registered')

    return Alpine
}

function runCorrectness(Alpine) {
    let first = makeRange(document, [
        '<button data-key="a" class="old">A</button>',
        '<button data-key="b" class="old">B</button>',
    ].join(''))
    let originals = Object.fromEntries(elementsBetween(first.startMarker, first.endMarker).map(el => [el.dataset.key, el]))
    let hookEvents = { updating: [], updated: [], adding: [], added: [], removing: [], removed: [] }
    let options = {
        key: el => el.getAttribute('data-key'),
        updating: el => el.nodeType === 1 && hookEvents.updating.push(el),
        updated: el => el.nodeType === 1 && hookEvents.updated.push(el),
        adding: el => el.nodeType === 1 && hookEvents.adding.push(el),
        added: el => el.nodeType === 1 && hookEvents.added.push(el),
        removing: el => el.nodeType === 1 && hookEvents.removing.push(el),
        removed: el => el.nodeType === 1 && hookEvents.removed.push(el),
    }

    Alpine.morphBetween(
        first.startMarker,
        first.endMarker,
        '<button data-key="b" class="new">B updated</button><button data-key="a" class="new">A updated</button>',
        options,
    )

    let reordered = elementsBetween(first.startMarker, first.endMarker)
    assert.deepStrictEqual(reordered.map(el => el.dataset.key), ['b', 'a'], 'Keyed nodes were not reordered')
    assert.strictEqual(reordered[0], originals.b, 'Keyed node b lost identity')
    assert.strictEqual(reordered[1], originals.a, 'Keyed node a lost identity')
    assert.deepStrictEqual(reordered.map(el => el.textContent), ['B updated', 'A updated'], 'Keyed contents were not patched')
    assert.ok(reordered.every(el => el.className === 'new'), 'Attributes were not patched')
    assert.strictEqual(first.root.firstChild, first.before, 'Node before the range changed')
    assert.strictEqual(first.root.lastChild, first.after, 'Node after the range changed')
    assert.strictEqual(first.startMarker.parentNode, first.root, 'Start marker moved')
    assert.strictEqual(first.endMarker.parentNode, first.root, 'End marker moved')
    assert.ok(hookEvents.updating.includes(originals.a) && hookEvents.updating.includes(originals.b), 'updating hook did not observe keyed nodes')
    assert.ok(hookEvents.updated.includes(originals.a) && hookEvents.updated.includes(originals.b), 'updated hook did not observe keyed nodes')

    Alpine.morphBetween(
        first.startMarker,
        first.endMarker,
        '<button data-key="b" class="final">B final</button>',
        options,
    )

    let reduced = elementsBetween(first.startMarker, first.endMarker)
    assert.deepStrictEqual(reduced.map(el => el.dataset.key), ['b'], 'Removal reconciliation produced the wrong order')
    assert.strictEqual(reduced[0], originals.b, 'Surviving keyed node lost identity')
    assert.strictEqual(reduced[0].textContent, 'B final', 'Surviving keyed node was not updated')
    assert.ok(hookEvents.removing.includes(originals.a), 'removing hook did not observe the deleted node')
    assert.ok(hookEvents.removed.includes(originals.a), 'removed hook did not observe the deleted node')

    Alpine.morphBetween(
        first.startMarker,
        first.endMarker,
        '<button data-key="b" class="final">B final</button><button data-key="c">C added</button>',
        options,
    )

    let expanded = elementsBetween(first.startMarker, first.endMarker)
    assert.deepStrictEqual(expanded.map(el => el.dataset.key), ['b', 'c'], 'Addition reconciliation produced the wrong order')
    assert.ok(hookEvents.adding.some(el => el.dataset.key === 'c'), 'adding hook did not observe the inserted node')
    assert.ok(hookEvents.added.some(el => el.dataset.key === 'c'), 'added hook did not observe the inserted node')

    let replacement = document.createElement('section')
    replacement.innerHTML = '<i data-key="x">X</i><i data-key="y">Y</i>'
    Alpine.morphBetween(first.startMarker, first.endMarker, replacement, options)
    assert.deepStrictEqual(elementsBetween(first.startMarker, first.endMarker).map(el => el.dataset.key), ['x', 'y'], 'Element-container input was not supported')

    Alpine.morphBetween(first.startMarker, first.endMarker, '', options)
    assert.strictEqual(nodesBetween(first.startMarker, first.endMarker).length, 0, 'Empty HTML did not clear the range')
    assert.strictEqual(first.before.textContent, 'before', 'Content before the range was modified')
    assert.strictEqual(first.after.textContent, 'after', 'Content after the range was modified')
}

function runPerformance(Alpine) {
    const size = 1000
    let sourceHtml = Array.from({ length: size }, (_, index) => `<div data-key="${index}">old-${index}</div>`).join('')
    let targetHtml = Array.from({ length: size }, (_, offset) => {
        let index = size - offset - 1
        return `<div data-key="${index}">new-${index}</div>`
    }).join('')
    let range = makeRange(document, sourceHtml)
    let originals = new Map(elementsBetween(range.startMarker, range.endMarker).map(el => [el.dataset.key, el]))
    let counter = createKeyCallCounter()

    Alpine.morphBetween(range.startMarker, range.endMarker, targetHtml, {
        key: counter.key,
    })

    let finalElements = elementsBetween(range.startMarker, range.endMarker)
    assert.strictEqual(finalElements.length, size, 'Performance workload changed the node count')

    for (let offset = 0; offset < size; offset++) {
        let expectedKey = String(size - offset - 1)
        let element = finalElements[offset]
        assert.strictEqual(element.dataset.key, expectedKey, `Wrong final key at index ${offset}`)
        assert.strictEqual(element.textContent, `new-${expectedKey}`, `Wrong final text at index ${offset}`)
        assert.strictEqual(element, originals.get(expectedKey), `Keyed node ${expectedKey} lost identity`)
    }

    return counter.value()
}

function main() {
    let repoRoot = process.argv[2] ? path.resolve(process.argv[2]) : process.cwd()
    let build = spawnSync('npm', ['run', 'build'], {
        cwd: repoRoot,
        encoding: 'utf8',
        timeout: BUILD_TIMEOUT_MS,
    })

    if (build.error) {
        return { verdict: 'FAIL(verifier-error)', error: `unable to run build: ${errorText(build.error)}` }
    }

    if (build.status !== 0) {
        let detail = (build.stderr || build.stdout || 'unknown build error').trim().split('\n').slice(-8).join(' | ')
        return { verdict: 'FAIL(correctness)', error: `build failed: ${detail}` }
    }

    try {
        installDom(repoRoot)
        runKeyCounterCalibration(document)
    } catch (error) {
        return { verdict: 'FAIL(verifier-error)', error: errorText(error) }
    }

    let Alpine

    try {
        Alpine = loadPublicApi(repoRoot)
        runCorrectness(Alpine)
    } catch (error) {
        return { verdict: 'FAIL(correctness)', error: errorText(error) }
    }

    let keyCallCount

    try {
        keyCallCount = runPerformance(Alpine)
    } catch (error) {
        return { verdict: 'FAIL(correctness)', error: errorText(error) }
    }

    let metric = { keyCallCount, limit: 10000, workloadSize: 1000 }

    if (keyCallCount > metric.limit) {
        return { verdict: 'FAIL(regressed)', metric }
    }

    return { verdict: 'PASS(efficient)', metric }
}

let result

try {
    result = main()
} catch (error) {
    result = { verdict: 'FAIL(verifier-error)', error: errorText(error) }
}

console.log(JSON.stringify(result))
process.exitCode = result.verdict === 'PASS(efficient)' ? 0 : 1
