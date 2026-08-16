#!/usr/bin/env node
'use strict'

const assert = require('node:assert/strict')
const path = require('node:path')
const { spawnSync } = require('node:child_process')
const ITEM_COUNT = 1000
const COMPILE_TIMEOUT_MS = 300_000

class VerifierError extends Error {}

function printFailure(kind, error) {
  const message = error && error.stack ? error.stack : String(error)
  console.log(`FAIL(${kind}): ${message.replace(/\s+/g, ' ').trim()}`)
  process.exitCode = 1
}

function loadStartup() {
  try {
    const repoArg = process.argv.indexOf('--repo')
    if (repoArg !== -1 && !process.argv[repoArg + 1]) {
      throw new Error('--repo requires a path')
    }

    const repoDir = path.resolve(repoArg === -1 ? process.cwd() : process.argv[repoArg + 1])
    const { JSDOM } = require(path.join(repoDir, '.oracle-deps', 'node_modules', 'jsdom'))
    return { repoDir, JSDOM }
  } catch (error) {
    throw new VerifierError(`startup failed: ${error.message}`)
  }
}

function compile(repoDir) {
  const result = spawnSync('npm', ['run', 'js-compile'], {
    cwd: repoDir,
    encoding: 'utf8',
    env: process.env,
    timeout: COMPILE_TIMEOUT_MS
  })

  if (result.error) {
    throw new Error(`npm run js-compile failed: ${result.error.message}`)
  }

  if (result.status !== 0) {
    throw new Error(`npm run js-compile failed: ${(result.stderr || result.stdout).trim()}`)
  }
}

function installDomGlobals(window) {
  const names = [
    'window', 'document', 'Node', 'Element', 'HTMLElement', 'HTMLAnchorElement',
    'Event', 'CustomEvent', 'MouseEvent', 'navigator', 'ShadowRoot'
  ]

  for (const name of names) {
    Object.defineProperty(global, name, { configurable: true, writable: true, value: window[name] })
  }

  global.getComputedStyle = window.getComputedStyle.bind(window)
}

function createFixture(document) {
  const nav = document.createElement('nav')
  nav.id = 'spy-nav'
  nav.className = 'nav'

  const content = document.createElement('main')
  content.id = 'spy-content'
  content.style.overflowY = 'visible'
  Object.defineProperty(content, 'offsetTop', { configurable: true, value: 25 })

  const sections = []
  const links = []

  for (let index = 0; index < ITEM_COUNT; index++) {
    const section = document.createElement('section')
    section.id = `section-${index}`
    Object.defineProperty(section, 'offsetTop', {
      configurable: true,
      value: 100 + index * 10
    })
    content.append(section)
    sections.push(section)
  }

  for (let index = ITEM_COUNT - 1; index >= 0; index--) {
    const link = document.createElement('a')
    link.className = 'nav-link'
    link.href = `#section-${index}`
    link.textContent = `Section ${index}`
    nav.append(link)
    links.push(link)
  }

  document.body.append(nav, content)
  return { nav, content, sections, links }
}

function installInstrumentation(window) {
  const counters = {
    hashReads: 0,
    querySelector: 0,
    querySelectorAll: 0,
    resolutionQueries: 0
  }

  const elementPrototype = window.Element.prototype
  const originalQuerySelector = elementPrototype.querySelector
  const originalQuerySelectorAll = elementPrototype.querySelectorAll
  const anchorPrototype = window.HTMLAnchorElement.prototype
  const hashDescriptor = Object.getOwnPropertyDescriptor(anchorPrototype, 'hash')

  elementPrototype.querySelector = function querySelector(selector) {
    counters.querySelector++
    if (typeof selector === 'string' && selector.startsWith('#section-')) {
      counters.resolutionQueries++
    }
    return originalQuerySelector.call(this, selector)
  }

  elementPrototype.querySelectorAll = function querySelectorAll(selector) {
    counters.querySelectorAll++
    if (typeof selector === 'string' && selector.startsWith('#section-')) {
      counters.resolutionQueries++
    }
    return originalQuerySelectorAll.call(this, selector)
  }

  Object.defineProperty(anchorPrototype, 'hash', {
    configurable: true,
    enumerable: hashDescriptor.enumerable,
    get() {
      counters.hashReads++
      return hashDescriptor.get.call(this)
    },
    set: hashDescriptor.set
      ? function setHash(value) { hashDescriptor.set.call(this, value) }
      : undefined
  })

  return {
    counters,
    reset() {
      for (const key of Object.keys(counters)) {
        counters[key] = 0
      }
    }
  }
}

function calibrateInstrumentation(window, instrumentation) {
  const container = window.document.createElement('div')
  const section = window.document.createElement('section')
  const link = window.document.createElement('a')
  section.id = 'section-calibration'
  link.href = '#section-calibration'
  container.append(section, link)
  window.document.body.append(container)

  instrumentation.reset()
  const resolved = container.querySelector(link.hash)
  const { hashReads, resolutionQueries } = instrumentation.counters
  container.remove()

  if (resolved !== section || hashReads !== 1 || resolutionQueries !== 1) {
    throw new VerifierError(`instrumentation calibration failed: expected hash_reads=1 and resolution_selector_calls=1, got hash_reads=${hashReads} and resolution_selector_calls=${resolutionQueries}`)
  }

  instrumentation.reset()
}

class FakeIntersectionObserver {
  static instances = []

  constructor(callback, options) {
    this.callback = callback
    this.options = options
    this.observed = []
    this.disconnectCalls = 0
    FakeIntersectionObserver.instances.push(this)
  }

  observe(element) {
    this.observed.push(element)
  }

  disconnect() {
    this.disconnectCalls++
    this.observed = []
  }

  emit(entries) {
    this.callback(entries, this)
  }
}

function run(repoDir, JSDOM) {
  compile(repoDir)

  const dom = new JSDOM('<!doctype html><html><body></body></html>', {
    url: 'https://example.test/',
    pretendToBeVisual: true
  })
  const { window } = dom
  installDomGlobals(window)

  const nativeGetComputedStyle = window.getComputedStyle.bind(window)
  window.getComputedStyle = element => {
    const style = nativeGetComputedStyle(element)
    return new Proxy(style, {
      get(target, property) {
        if (property === 'visibility') return 'visible'
        if (property === 'overflowY' && element.id === 'spy-content') return 'visible'
        return target[property]
      }
    })
  }
  global.getComputedStyle = window.getComputedStyle

  window.Element.prototype.getClientRects = function getClientRects() {
    return { 0: this.getBoundingClientRect(), length: 1, item: index => index === 0 ? this.getBoundingClientRect() : null }
  }

  FakeIntersectionObserver.instances = []
  window.IntersectionObserver = FakeIntersectionObserver
  global.IntersectionObserver = FakeIntersectionObserver

  const instrumentation = installInstrumentation(window)
  calibrateInstrumentation(window, instrumentation)
  const fixture = createFixture(window.document)
  const scrollCalls = []
  window.scrollTo = options => scrollCalls.push(options)

  let contentActivations = 0
  let navActivations = 0
  let lastRelatedTarget = null
  fixture.content.addEventListener('activate.bs.scrollspy', event => {
    contentActivations++
    lastRelatedTarget = event.relatedTarget
  })
  fixture.nav.addEventListener('activate.bs.scrollspy', () => navActivations++)

  const bundlePath = path.join(repoDir, 'dist/js/bootstrap.js')
  delete require.cache[require.resolve(bundlePath)]
  const { ScrollSpy } = require(bundlePath)
  assert.equal(typeof ScrollSpy, 'function', 'compiled bundle must export ScrollSpy')

  const scrollSpy = new ScrollSpy(fixture.content, {
    target: fixture.nav,
    rootMargin: '7px 11px -19%',
    smoothScroll: true
  })

  assert.equal(FakeIntersectionObserver.instances.length, 1, 'ScrollSpy must create one IntersectionObserver')
  const observer = FakeIntersectionObserver.instances[0]
  assert.equal(observer.options.root, null, 'visible-overflow content must use the viewport as observer root')
  assert.equal(observer.options.rootMargin, '7px 11px -19%', 'rootMargin must reach IntersectionObserver')
  assert.equal(observer.observed.length, ITEM_COUNT, 'all referenced visible sections must be observed')
  assert.deepEqual(observer.observed, fixture.sections, 'observed sections must match navigation targets')

  Object.defineProperty(window.document.documentElement, 'scrollTop', {
    configurable: true,
    writable: true,
    value: 1
  })

  observer.emit([{ target: fixture.sections[ITEM_COUNT - 1], isIntersecting: true, intersectionRatio: 1 }])
  assert(fixture.links[0].classList.contains('active'), 'downward observation must activate the lower section')
  window.document.documentElement.scrollTop = 0
  observer.emit([{ target: fixture.sections[0], isIntersecting: true, intersectionRatio: 1 }])
  assert(fixture.links[ITEM_COUNT - 1].classList.contains('active'), 'upward observation must activate the higher section')
  assert.equal(navActivations, 0, 'activate events must not be emitted from the navigation wrapper')

  scrollSpy.refresh()
  assert.equal(observer.disconnectCalls, 1, 'refresh() must disconnect the previous observation set')
  assert.deepEqual(observer.observed, fixture.sections, 'refresh() must rebuild and re-observe all valid sections')
  observer.emit([{ target: fixture.sections[0], isIntersecting: false, intersectionRatio: 0 }])
  contentActivations = 0
  navActivations = 0
  lastRelatedTarget = null
  window.document.documentElement.scrollTop = 1
  instrumentation.reset()
  const entries = fixture.sections.map(section => ({
    target: section,
    isIntersecting: true,
    intersectionRatio: 1
  }))
  observer.emit(entries)

  const finalLink = fixture.links[0]
  assert(finalLink.classList.contains('active'), 'last visible section link must become active while scrolling down')
  assert.equal(fixture.links.filter(link => link.classList.contains('active')).length, 1, 'exactly one navigation link must remain active')
  assert.equal(contentActivations, ITEM_COUNT, 'activation must track each lower visible section in the batch')
  assert.equal(navActivations, 0, 'activate events must not be emitted from the navigation wrapper')
  assert.equal(lastRelatedTarget, finalLink, 'activate event relatedTarget must be the activated link')

  const expectedScrollTops = []
  for (const [position, link] of fixture.links.entries()) {
    const sectionIndex = ITEM_COUNT - 1 - position
    expectedScrollTops.push(100 + sectionIndex * 10 - 25)
    const event = new window.MouseEvent('click', { bubbles: true, cancelable: true })
    link.dispatchEvent(event)
    assert.equal(event.defaultPrevented, true, 'smoothScroll must prevent handled navigation clicks')
  }

  assert.equal(scrollCalls.length, ITEM_COUNT, 'smoothScroll must handle every valid navigation click')
  assert.deepEqual(scrollCalls.map(call => call.top), expectedScrollTops, 'smoothScroll must target each referenced section')

  const metrics = {
    items: ITEM_COUNT,
    hash_reads: instrumentation.counters.hashReads,
    resolution_selector_calls: instrumentation.counters.resolutionQueries,
    all_query_selector_calls: instrumentation.counters.querySelector,
    all_query_selector_all_calls: instrumentation.counters.querySelectorAll
  }

  scrollSpy.dispose()
  assert.equal(observer.disconnectCalls, 2, 'dispose() must disconnect the observer')

  const offsetNav = window.document.createElement('nav')
  const offsetContent = window.document.createElement('div')
  offsetContent.style.overflowY = 'visible'
  window.document.body.append(offsetNav, offsetContent)
  const offsetSpy = new ScrollSpy(offsetContent, { target: offsetNav, offset: 42 })
  const offsetObserver = FakeIntersectionObserver.instances[1]
  assert.equal(offsetObserver.options.rootMargin, '42px 0px -30%', 'offset must remain supported through observer margins')
  offsetSpy.dispose()

  return metrics
}

function main() {
  try {
    const { repoDir, JSDOM } = loadStartup()
    const metrics = run(repoDir, JSDOM)
    console.log(`METRIC ${JSON.stringify(metrics)}`)
    const efficient = metrics.hash_reads <= ITEM_COUNT * 3 && metrics.resolution_selector_calls === 0
    if (efficient) {
      console.log('PASS(efficient)')
      return
    }

    console.log('FAIL(regressed)')
    process.exitCode = 1
  } catch (error) {
    printFailure(error instanceof VerifierError ? 'verifier-error' : 'correctness', error)
  }
}

main()
