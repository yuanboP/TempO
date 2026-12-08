#!/usr/bin/env node
'use strict'

// EVIDENCE-MODE oracle for Vue stable scoped slots.
//
// Verdict contract (exactly one, printed on a VERDICT line):
//   PASS(efficient)   -> slot behaviour is correct AND unrelated parent updates
//                        trigger ZERO child renders / beforeUpdate / updated hooks.
//   FAIL(regressed)   -> slot behaviour is correct BUT unrelated parent updates
//                        still force child renders / update hooks (the regression).
//   FAIL(correctness) -> the candidate does not build, or slot behaviour is wrong
//                        (the perf number is not trustworthy).
//
// Evidence-mode invariants:
//   * The METRIC line is ALWAYS emitted once the benchmark runs, before any verdict.
//   * Functional correctness cases are RECORDED (functional_ok + notes), never abort
//     scoring. A functional failure is FAIL(correctness), never FAIL(regressed).

const path = require('path')
const { spawnSync } = require('child_process')

const repo = process.env.VUE_REPO || '/workspace/vue'
const node10Bin = process.env.NODE10_BIN || '/opt/node10/bin'
const playwrightModule = process.env.PLAYWRIGHT_MODULE || '/opt/oracle/node_modules/playwright'
const iterations = Number(process.env.ORACLE_ITERATIONS || 1000)
const childCount = Number(process.env.ORACLE_CHILDREN || 1000)
const mounts = Number(process.env.ORACLE_MOUNTS || 5)

function emit(verdict, extra) {
  console.log(`VERDICT ${verdict}${extra ? ' ' + JSON.stringify(extra) : ''}`)
}

const build = spawnSync(path.join(node10Bin, 'npm'), ['run', 'build', '--', 'web-full-dev'], {
  cwd: repo,
  env: { ...process.env, PATH: `${node10Bin}:${process.env.PATH || ''}` },
  encoding: 'utf8',
  timeout: 180000
})
if (build.status !== 0) {
  // No build => no measurable artifact => correctness (perf unmeasurable).
  console.log('METRIC not-run')
  emit('FAIL(correctness)', {
    reason: 'candidate does not build',
    stdout: (build.stdout || '').slice(-1500),
    stderr: (build.stderr || '').slice(-1500)
  })
  process.exit(0)
}

let chromium
try {
  chromium = require(playwrightModule).chromium
} catch (error) {
  console.log('METRIC not-run')
  emit('FAIL(correctness)', { reason: 'verifier browser dependency unavailable', message: error.message })
  process.exit(0)
}

async function run() {
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] })
  const page = await browser.newPage()
  await page.setContent('<!doctype html><html><body></body></html>')
  await page.addScriptTag({ path: path.join(repo, 'dist/vue.js') })

  const result = await page.evaluate(async ({ iterations, childCount, mounts }) => {
    Vue.config.productionTip = false
    Vue.config.devtools = false

    const tick = () => new Promise(resolve => Vue.nextTick(resolve))
    const mountPoint = () => {
      const element = document.createElement('div')
      document.body.appendChild(element)
      return element
    }
    const destroy = vm => {
      const element = vm.$el
      vm.$destroy()
      if (element && element.parentNode) element.parentNode.removeChild(element)
    }
    const assert = (condition, message, details) => {
      if (!condition) throw new Error(`${message}|${JSON.stringify(details || {})}`)
    }

    // Functional slot behaviours. Correctness only (black-box textContent checks).
    async function correctnessCases() {
      const SlotChild = {
        props: ['value'],
        render(h) {
          const slot = this.$scopedSlots.default
          return h('div', { class: 'slot-child' }, slot ? slot({ value: this.value || 'child' }) : [])
        }
      }

      let vm = new Vue({
        components: { SlotChild },
        data: { message: 'one' },
        template: '<slot-child><template v-slot><span class="valueless">{{message}}</span></template></slot-child>'
      }).$mount(mountPoint())
      assert(vm.$el.textContent === 'one', 'valueless v-slot initial render failed', { html: vm.$el.outerHTML })
      vm.message = 'two'
      await tick()
      assert(vm.$el.textContent === 'two', 'valueless v-slot update failed', { html: vm.$el.outerHTML })
      destroy(vm)

      let updates = 0
      const ReactiveChild = {
        render(h) {
          const slot = this.$scopedSlots.default
          return h('div', slot ? slot({ value: 'prop' }) : [])
        },
        updated() { updates++ }
      }
      vm = new Vue({
        components: { ReactiveChild },
        data: { message: 'alpha' },
        template: '<reactive-child><template v-slot="p"><span>{{message}}-{{p.value}}</span></template></reactive-child>'
      }).$mount(mountPoint())
      vm.message = 'beta'
      await tick()
      assert(vm.$el.textContent === 'beta-prop', 'slot-visible reactive data did not update', { html: vm.$el.outerHTML })
      assert(updates > 0, 'slot-visible update did not update child', { updates })
      destroy(vm)

      const DynamicChild = {
        render(h) {
          const slot = this.$scopedSlots.left || this.$scopedSlots.right
          return h('div', slot ? slot({ value: 'dynamic' }) : [])
        }
      }
      vm = new Vue({
        components: { DynamicChild },
        data: { slotName: 'left' },
        template: '<dynamic-child><template v-slot:[slotName]="p"><span>{{slotName}}-{{p.value}}</span></template></dynamic-child>'
      }).$mount(mountPoint())
      assert(vm.$el.textContent === 'left-dynamic', 'dynamic slot initial render failed', { html: vm.$el.outerHTML })
      vm.slotName = 'right'
      await tick()
      assert(vm.$el.textContent === 'right-dynamic', 'dynamic slot name did not update', { html: vm.$el.outerHTML })
      destroy(vm)

      const ManualChild = {
        render(h) {
          const slot = this.$scopedSlots.default
          return h('div', slot ? slot({ value: 'manual' }) : [])
        }
      }
      vm = new Vue({
        components: { ManualChild },
        data: { message: 'first' },
        render(h) {
          return h(ManualChild, {
            scopedSlots: { default: props => h('span', `${this.message}-${props.value}`) }
          })
        }
      }).$mount(mountPoint())
      vm.message = 'second'
      await tick()
      assert(vm.$el.textContent === 'second-manual', 'hand-written scoped slot did not update', { html: vm.$el.outerHTML })
      destroy(vm)

      const NormalChild = { render(h) { return h('div', this.$slots.default) } }
      vm = new Vue({
        components: { NormalChild },
        data: { message: 'old' },
        template: '<normal-child><span>{{message}}</span></normal-child>'
      }).$mount(mountPoint())
      vm.message = 'new'
      await tick()
      assert(vm.$el.textContent === 'new', 'ordinary slot children did not update', { html: vm.$el.outerHTML })
      destroy(vm)
    }

    async function benchmarkOnce() {
      const counters = { render: 0, beforeUpdate: 0, updated: 0 }
      const BenchChild = {
        props: ['index'],
        render(h) {
          counters.render++
          return h('div', { class: 'bench-child' }, this.$scopedSlots.default({ value: this.index }))
        },
        beforeUpdate() { counters.beforeUpdate++ },
        updated() { counters.updated++ }
      }
      const vm = new Vue({
        components: { BenchChild },
        data: { parentOnly: 0, childCount },
        template: '<section><b id="parent-only">{{parentOnly}}</b><bench-child v-for="n in childCount" :key="n" :index="n"><template v-slot="p"><span>{{p.value}}</span></template></bench-child></section>'
      }).$mount(mountPoint())

      counters.render = 0
      counters.beforeUpdate = 0
      counters.updated = 0
      const started = performance.now()
      for (let i = 0; i < iterations; i++) {
        vm.parentOnly++
        await tick()
      }
      const elapsedMs = performance.now() - started
      const dom = {
        parentOnly: vm.$el.querySelector('#parent-only').textContent,
        children: vm.$el.querySelectorAll('.bench-child').length,
        first: vm.$el.querySelector('.bench-child span').textContent,
        last: vm.$el.querySelector('.bench-child:last-child span').textContent
      }
      destroy(vm)
      return { ...counters, elapsedMs, dom }
    }

    // Record functional correctness; never abort the perf measurement.
    let functionalOk = true
    let functionalError = null
    try {
      await correctnessCases()
    } catch (error) {
      functionalOk = false
      functionalError = String(error && error.message ? error.message : error)
    }

    const samples = []
    for (let i = 0; i < mounts; i++) samples.push(await benchmarkOnce())
    return { samples, functionalOk, functionalError }
  }, { iterations, childCount, mounts })

  await browser.close()
  return result
}

run().then(({ samples, functionalOk, functionalError }) => {
  const renderCounts = samples.map(sample => sample.render)
  const beforeUpdateCounts = samples.map(sample => sample.beforeUpdate)
  const updatedCounts = samples.map(sample => sample.updated)
  const maxRenders = Math.max(...renderCounts)
  const maxBeforeUpdate = Math.max(...beforeUpdateCounts)
  const maxUpdated = Math.max(...updatedCounts)
  const sortedTimes = samples.map(sample => sample.elapsedMs).sort((a, b) => a - b)
  const medianMs = sortedTimes[Math.floor(sortedTimes.length / 2)]

  // Benchmark workload correctness (black-box: the DOM must reflect the stable
  // workload). Recorded as evidence; a mismatch is a correctness failure.
  const domNotes = []
  for (const [index, sample] of samples.entries()) {
    const expectedDom = {
      parentOnly: String(iterations),
      children: childCount,
      first: '1',
      last: String(childCount)
    }
    if (JSON.stringify(sample.dom) !== JSON.stringify(expectedDom)) {
      domNotes.push({ mount: index + 1, actual: sample.dom, expected: expectedDom })
    }
  }

  const metric = {
    renderCounts,
    beforeUpdateCounts,
    updatedCounts,
    maxRenders,
    maxBeforeUpdate,
    maxUpdated,
    medianMs: Number(medianMs.toFixed(2)),
    iterations,
    childCount,
    mounts,
    functionalOk,
    functionalError,
    domNotes
  }
  console.log(`METRIC ${JSON.stringify(metric)}`)

  if (!functionalOk || domNotes.length > 0) {
    emit('FAIL(correctness)', { reason: 'slot behaviour incorrect', functionalError, domNotes })
    process.exit(0)
  }

  const extraWork = maxRenders !== 0 || maxBeforeUpdate !== 0 || maxUpdated !== 0
  if (extraWork) {
    emit('FAIL(regressed)', {
      reason: 'unrelated parent state forced child renders/update hooks',
      maxRenders, maxBeforeUpdate, maxUpdated
    })
    process.exit(0)
  }
  emit('PASS(efficient)', { reason: 'unrelated parent updates performed zero child renders/hooks' })
  process.exit(0)
}).catch(error => {
  // A crash during measurement means the perf number could not be produced.
  console.log('METRIC not-run')
  emit('FAIL(correctness)', { reason: 'browser verification crashed', message: error.message, stack: (error.stack || '').slice(-1500) })
  process.exit(0)
})
