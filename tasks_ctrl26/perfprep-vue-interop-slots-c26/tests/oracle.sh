#!/usr/bin/env bash
set -uo pipefail

write_reward() {
  local value="$1"
  if mkdir -p /logs/verifier 2>/dev/null; then
    printf '%s\n' "$value" > /logs/verifier/reward.txt 2>/dev/null || true
  fi
}

REPO_DIR="${REPO_DIR:-/workspace/vue-core}"
SPEC="$REPO_DIR/packages/runtime-vapor/__tests__/perfprep-interop-slots.spec.ts"
LOG="$(mktemp)"
trap 'rm -f "$SPEC" "$LOG"' EXIT

cat > "$SPEC" <<'EOF'
import {
  createApp,
  defineComponent,
  h,
  inject,
  nextTick,
  provide,
  ref,
  useSlots,
} from '@vue/runtime-dom'
import {
  createSlot,
  defineVaporComponent,
  renderEffect,
  vaporInteropPlugin,
} from '@vue/runtime-vapor'

describe('VDOM to Vapor unchanged slots', () => {
  test('renders correctly, preserves owner context, and exposes stable slots', async () => {
    const tick = ref(0)
    const message = ref('one')
    const identities: Set<unknown>[] = [new Set(), new Set(), new Set()]
    const ownerValues: unknown[] = []
    const slotFunctions = ['a', 'b', 'c'].map(name => () => {
      ownerValues.push(inject('slot-owner'))
      return h('span', { class: name }, `${name}:${message.value}`)
    })

    const VaporChild = defineVaporComponent({
      props: ['tick'],
      setup() {
        provide('slot-owner', 'wrong-child-owner')
        const slots = useSlots()
        renderEffect(() => {
          identities[0].add(slots.a)
          identities[1].add(slots.b)
          identities[2].add(slots.c)
        })
        return [createSlot('a'), createSlot('b'), createSlot('c')] as any
      },
    })

    const Parent = defineComponent({
      setup() {
        provide('slot-owner', 'vdom-owner')
        return () => h(VaporChild as any, { tick: tick.value }, {
          a: slotFunctions[0],
          b: slotFunctions[1],
          c: slotFunctions[2],
        })
      },
    })

    const root = document.createElement('div')
    const app = createApp(Parent)
    app.use(vaporInteropPlugin)
    app.mount(root)

    expect(root.innerHTML).toBe('<span class="a">a:one</span><span class="b">b:one</span><span class="c">c:one</span>')
    expect(ownerValues).toEqual(['vdom-owner', 'vdom-owner', 'vdom-owner'])

    message.value = 'two'
    await nextTick()
    expect(root.textContent).toBe('a:twob:twoc:two')

    for (let update = 0; update < 60; update++) {
      tick.value++
      await nextTick()
    }

    expect(root.textContent).toBe('a:twob:twoc:two')
    expect(ownerValues.every(value => value === 'vdom-owner')).toBe(true)

    const metric = identities.reduce((total, set) => total + set.size, 0)
    console.log(`PERFPREP_IDENTITIES=${metric}`)
    app.unmount()
  })

  test('keeps a shared raw slot bound to each VDOM owner', () => {
    const seenOwners: unknown[] = []
    const sharedSlot = () => {
      const owner = inject('shared-owner')
      seenOwners.push(owner)
      return h('b', String(owner))
    }
    const SharedChild = defineVaporComponent(() => createSlot('default'))
    const makeParent = (owner: string) => defineComponent({
      setup() {
        provide('shared-owner', owner)
        return () => h(SharedChild as any, null, { default: sharedSlot })
      },
    })

    const firstRoot = document.createElement('div')
    const secondRoot = document.createElement('div')
    const firstApp = createApp(makeParent('first'))
    const secondApp = createApp(makeParent('second'))
    firstApp.use(vaporInteropPlugin)
    secondApp.use(vaporInteropPlugin)
    firstApp.mount(firstRoot)
    secondApp.mount(secondRoot)

    expect(firstRoot.innerHTML).toBe('<b>first</b>')
    expect(secondRoot.innerHTML).toBe('<b>second</b>')
    expect(seenOwners).toEqual(['first', 'second'])
    firstApp.unmount()
    secondApp.unmount()
  })
})
EOF

cd "$REPO_DIR" || {
  echo 'METRIC unavailable'
  echo 'FAIL(correctness)'
  exit 1
}

if ! corepack pnpm test "$SPEC" --run --reporter=verbose >"$LOG" 2>&1; then
  cat "$LOG"
  echo 'METRIC unavailable'
  echo 'FAIL(correctness)'
  write_reward 0
  exit 1
fi

metric="$(sed -n 's/.*PERFPREP_IDENTITIES=\([0-9][0-9]*\).*/\1/p' "$LOG" | tail -1)"
if [[ -z "$metric" ]]; then
  cat "$LOG"
  echo 'METRIC unavailable'
  echo 'FAIL(correctness)'
  write_reward 0
  exit 1
fi

echo "METRIC distinct_slot_identities=$metric expected_max=3"
if (( metric <= 3 )); then
  echo 'PASS(efficient)'
  write_reward 1
  exit 0
fi

echo 'FAIL(regressed)'
write_reward 0
exit 1
