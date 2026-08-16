#!/usr/bin/env node
'use strict'

const path = require('path')
const { spawnSync } = require('child_process')

const repo = path.resolve(process.env.ALPINE_REPO || process.cwd())
const caseName = process.argv.find(argument => argument.startsWith('--case='))?.slice(7)
const knownCases = new Set(['calibration', 'element', 'document', 'performance'])

main().catch(error => verdict('FAIL(verifier-error)', errorText(error)))

async function main() {
    if (!caseName) return runOracle()
    if (!knownCases.has(caseName)) throw new Error(`unknown case: ${caseName}`)

    const result = await runCase(caseName)
    console.log(JSON.stringify(result))

    if (caseName === 'calibration' && !result.ok) {
        verdict('FAIL(verifier-error)', result.error || 'counter calibration failed')
    }

    if (!result.ok) verdict('FAIL(correctness)', result.error || `${caseName} case failed`)

    verdict('PASS(efficient)')
}

function runOracle() {
    const build = spawnSync('npm', ['run', 'build'], {
        cwd: repo,
        encoding: 'utf8',
        timeout: 300000,
    })

    if (build.status !== 0) {
        process.stderr.write(build.stdout || '')
        process.stderr.write(build.stderr || '')
        verdict('FAIL(correctness)', 'build failed')
    }

    const calibration = childCase('calibration')

    if (!calibration.ok) {
        verdict('FAIL(verifier-error)', calibration.error || 'counter calibration failed')
    }

    console.log(
        `CALIBRATION constructorCount=${calibration.constructorCount} ` +
        `observeCount=${calibration.observeCount} ` +
        `nativeDeliveryCount=${calibration.nativeDeliveryCount}`,
    )

    const element = childCase('element')
    const documentCase = childCase('document')

    if (!element.ok || !documentCase.ok) {
        console.log(`CORRECTNESS element=${element.ok} document=${documentCase.ok}`)
        verdict('FAIL(correctness)', element.error || documentCase.error || JSON.stringify({ element, document: documentCase }))
    }

    console.log('CORRECTNESS element=true document=true cleanup=true')

    const performance = childCase('performance')

    if (!performance.ok || performance.expressionCount !== 1000) {
        verdict('FAIL(correctness)', performance.error || `expected 1000 expressions, got ${performance.expressionCount}`)
    }

    console.log(
        `METRIC constructorCount=${performance.constructorCount} ` +
        `observeCount=${performance.observeCount} ` +
        `nativeDeliveryCount=${performance.nativeDeliveryCount} ` +
        `expressionCount=${performance.expressionCount}`,
    )

    if (
        performance.constructorCount === 1 &&
        performance.observeCount === 1 &&
        performance.nativeDeliveryCount === 1
    ) {
        verdict('PASS(efficient)')
    }

    verdict('FAIL(regressed)', 'document listeners do not share one native observer delivery')
}

function childCase(name) {
    const child = spawnSync(process.execPath, [__filename, `--case=${name}`], {
        cwd: repo,
        env: { ...process.env, ALPINE_REPO: repo },
        encoding: 'utf8',
        timeout: 120000,
    })

    const resultLine = child.stdout
        .trim()
        .split('\n')
        .find(line => line.trim().startsWith('{'))

    if (resultLine) {
        try {
            return JSON.parse(resultLine)
        } catch {
            return { ok: false, error: `${name} case returned invalid JSON: ${resultLine}` }
        }
    }

    if (child.status !== 0) {
        return {
            ok: false,
            error: `${name} case crashed: ${(child.stderr || child.stdout || '').trim()}`,
        }
    }

    return { ok: false, error: `${name} case returned invalid output: ${child.stdout.trim()}` }
}

async function runCase(name) {
    const { JSDOM } = require(path.join(repo, 'node_modules/jsdom'))
    const dom = new JSDOM('<!doctype html><html><body></body></html>', {
        url: 'http://localhost/',
        pretendToBeVisual: true,
    })

    installDomGlobals(dom.window)

    const metrics = {
        constructorCount: 0,
        observeCount: 0,
        nativeDeliveryCount: 0,
    }
    const breakInstrument = process.env.ORACLE_BREAK_INSTRUMENT === '1'
    const observers = []

    class FakeResizeObserver {
        constructor(callback) {
            this.callback = callback
            this.targets = new Set()
            this.active = true
            observers.push(this)
            if (!breakInstrument) metrics.constructorCount++
        }

        observe(target) {
            this.targets.add(target)
            if (!breakInstrument) metrics.observeCount++
        }

        unobserve(target) {
            this.targets.delete(target)
        }

        disconnect() {
            this.active = false
            this.targets.clear()
        }
    }

    global.ResizeObserver = FakeResizeObserver
    dom.window.ResizeObserver = FakeResizeObserver

    Object.defineProperty(dom.window, 'innerWidth', { configurable: true, value: 1280 })
    Object.defineProperty(dom.window, 'innerHeight', { configurable: true, value: 720 })
    Object.defineProperty(dom.window.document.documentElement, 'clientWidth', { configurable: true, value: 1280 })
    Object.defineProperty(dom.window.document.documentElement, 'clientHeight', { configurable: true, value: 720 })

    if (name === 'calibration') {
        const target = dom.window.document.documentElement
        const first = new FakeResizeObserver(() => {})
        const second = new FakeResizeObserver(() => {})
        first.observe(target)
        second.observe(target)

        observers.forEach(observer => {
            if (!observer.active || !observer.targets.has(target)) return
            if (!breakInstrument) metrics.nativeDeliveryCount++
            observer.callback([], observer)
        })

        const ok = metrics.constructorCount === 2 &&
            metrics.observeCount === 2 &&
            metrics.nativeDeliveryCount === 2

        return {
            ok,
            error: ok ? undefined : `counter calibration expected 2/2/2, got ${metrics.constructorCount}/${metrics.observeCount}/${metrics.nativeDeliveryCount}`,
            ...metrics,
        }
    }

    const alpineModule = require(path.join(repo, 'packages/alpinejs/dist/module.cjs.js'))
    const resizeModule = require(path.join(repo, 'packages/resize/dist/module.cjs.js'))
    const Alpine = alpineModule.Alpine || alpineModule.default || alpineModule
    const resize = resizeModule.default || resizeModule.resize || resizeModule

    if (typeof resize !== 'function') {
        return { ok: false, error: '@alpinejs/resize does not export a plugin function' }
    }

    Alpine.plugin(resize)

    const delivery = (observer, target, width, height) => {
        if (!observer.active || !observer.targets.has(target)) return

        const size = { inlineSize: width, blockSize: height }
        const boxSize = Object.assign([size], size)
        Object.defineProperty(target, 'clientWidth', { configurable: true, value: width })
        Object.defineProperty(target, 'clientHeight', { configurable: true, value: height })
        target.getBoundingClientRect = () => ({ width, height, top: 0, right: width, bottom: height, left: 0 })

        if (target === dom.window.document.documentElement) {
            Object.defineProperty(dom.window, 'innerWidth', { configurable: true, value: width })
            Object.defineProperty(dom.window, 'innerHeight', { configurable: true, value: height })
        }

        if (!breakInstrument) metrics.nativeDeliveryCount++
        observer.callback([{
            target,
            borderBoxSize: boxSize,
            contentBoxSize: boxSize,
            contentRect: { width, height },
        }], observer)
    }

    const deliverTarget = (target, width, height) => {
        observers.forEach(observer => delivery(observer, target, width, height))
    }

    if (name === 'element') {
        let calls = 0
        let lastWidth = 0
        let lastHeight = 0
        dom.window.recordResize = (width, height) => {
            calls++
            lastWidth = width
            lastHeight = height
        }

        dom.window.document.body.innerHTML = `
            <div x-data>
                <div id="target" x-resize="window.recordResize($width, $height)"></div>
            </div>
        `
        Alpine.start()

        const target = dom.window.document.getElementById('target')
        const observedTarget = observers.some(observer => observer.targets.has(target))
        deliverTarget(target, 321, 123)

        target.remove()
        await flushMutations()
        const disconnected = observers.every(observer => !observer.targets.has(target))

        return {
            ok: observedTarget && calls === 1 && lastWidth === 321 && lastHeight === 123 && disconnected,
            observedTarget,
            calls,
            lastWidth,
            lastHeight,
            disconnected,
        }
    }

    if (name === 'document') {
        const calls = [0, 0, 0]
        const widths = [0, 0, 0]
        const heights = [0, 0, 0]
        dom.window.recordResize = (index, width, height) => {
            calls[index]++
            widths[index] = width
            heights[index] = height
        }

        dom.window.document.body.innerHTML = `
            <div x-data>
                <div id="listener-0" x-resize.document="window.recordResize(0, $width, $height)"></div>
                <div id="listener-1" x-resize.document="window.recordResize(1, $width, $height)"></div>
                <div id="listener-2" x-resize.document="window.recordResize(2, $width, $height)"></div>
            </div>
        `
        Alpine.start()

        const documentElement = dom.window.document.documentElement
        const observesDocument = observers.length > 0 && observers.every(observer => observer.targets.has(documentElement))
        deliverTarget(documentElement, 1280, 720)

        dom.window.document.getElementById('listener-1').remove()
        await flushMutations()
        deliverTarget(documentElement, 1440, 900)

        const cleanupWorked = calls[0] === 2 && calls[1] === 1 && calls[2] === 2
        const dimensionsWorked = widths[0] === 1440 && heights[0] === 900 && widths[1] === 1280 && heights[1] === 720

        return {
            ok: observesDocument && cleanupWorked && dimensionsWorked,
            observesDocument,
            cleanupWorked,
            dimensionsWorked,
            calls,
            widths,
            heights,
        }
    }

    if (name === 'performance') {
        let expressionCount = 0
        dom.window.recordResize = (width, height) => {
            if (width === 1600 && height === 1000) expressionCount++
        }

        const listeners = Array.from(
            { length: 1000 },
            () => '<div x-resize.document="window.recordResize($width, $height)"></div>',
        ).join('')

        dom.window.document.body.innerHTML = `<div x-data>${listeners}</div>`
        Alpine.start()
        deliverTarget(dom.window.document.documentElement, 1600, 1000)

        return {
            ok: expressionCount === 1000,
            expressionCount,
            ...metrics,
        }
    }

    throw new Error(`unknown case: ${name}`)
}

function installDomGlobals(window) {
    global.window = window
    global.document = window.document
    Object.defineProperty(global, 'navigator', { configurable: true, value: window.navigator })
    global.MutationObserver = window.MutationObserver
    global.CustomEvent = window.CustomEvent
    global.Element = window.Element
    global.HTMLElement = window.HTMLElement
    global.ShadowRoot = window.ShadowRoot
    global.Node = window.Node
    global.getComputedStyle = window.getComputedStyle.bind(window)
    global.requestAnimationFrame = window.requestAnimationFrame.bind(window)
    global.cancelAnimationFrame = window.cancelAnimationFrame.bind(window)
}

function flushMutations() {
    return new Promise(resolve => setTimeout(resolve, 0))
}

function verdict(label, detail) {
    if (detail) console.log(`DETAIL ${detail}`)
    console.log(label)
    process.exit(label === 'PASS(efficient)' ? 0 : 1)
}

function errorText(error) {
    return error?.stack || error?.message || String(error)
}
