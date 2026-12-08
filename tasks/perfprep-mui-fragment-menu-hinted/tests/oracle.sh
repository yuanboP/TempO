#!/usr/bin/env bash
set -uo pipefail
ROOT="${1:-/workspace/material-ui}"
cd "$ROOT"
MENU_LIST="packages/mui-material/src/MenuList/MenuList.js"
ORACLE_TEST="packages/mui-material/src/MenuList/perfprep.oracle.test.js"
BACKUP="$(mktemp)"
OUTPUT="$(mktemp)"
cleanup() {
  cp "$BACKUP" "$MENU_LIST"
  rm -f "$BACKUP" "$OUTPUT" "$ORACLE_TEST"
}
trap cleanup EXIT
cp "$MENU_LIST" "$BACKUP"

cat > "$ORACLE_TEST" <<'TEST_EOF'
import * as React from 'react';
import { expect } from 'chai';
import { act, createRenderer, fireEvent, screen } from '@mui/internal-test-utils';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';

function NestedMenu({ showOdd, selected = 7, count = 20 }) {
  const groups = [];
  for (let outer = 0; outer < Math.ceil(count / 100); outer += 1) {
    const innerGroups = [];
    for (let inner = 0; inner < 10; inner += 1) {
      if (inner % 2 === 1 && !showOdd) {
        innerGroups.push(<React.Fragment key={inner} />);
        continue;
      }
      const items = [];
      for (let offset = 0; offset < 10; offset += 1) {
        const item = outer * 100 + inner * 10 + offset;
        if (item >= count) {
          break;
        }
        items.push(
          <MenuItem key={item} disabled={item % 17 === 0} selected={item === selected}>
            Item {item}
          </MenuItem>,
        );
      }
      innerGroups.push(<React.Fragment key={inner}>{items}</React.Fragment>);
    }
    groups.push(<React.Fragment key={outer}>{innerGroups}</React.Fragment>);
  }

  return (
    <React.Fragment>
      <button>anchor</button>
      <Menu
        anchorEl={() => document.body}
        disablePortal
        keepMounted
        open
        transitionDuration={0}
      >
        <div data-testid="non-item">heading</div>
        {groups}
      </Menu>
    </React.Fragment>
  );
}

function getEnabledItems() {
  return screen
    .getAllByRole('menuitem', { hidden: true })
    .filter((item) => item.getAttribute('aria-disabled') !== 'true');
}

function pressArrowDown(menu) {
  fireEvent.keyDown(document.activeElement === document.body ? menu : document.activeElement, {
    key: 'ArrowDown',
    bubbles: true,
  });
}

describe('perf-prep Menu oracle', () => {
  const { render } = createRenderer();

  it('supports nested fragments, conditionals, selection, disabled items, and DOM-order navigation', () => {
    const { rerender } = render(<NestedMenu showOdd selected={7} count={20} />);
    const menu = screen.getByRole('menu', { hidden: true });
    let enabledItems = getEnabledItems();

    expect(screen.getByTestId('non-item')).not.to.have.attribute('tabindex');
    expect(document.activeElement).to.equal(screen.getByText('Item 7'));

    for (let step = 0; step < enabledItems.length; step += 1) {
      const currentIndex = enabledItems.indexOf(document.activeElement);
      const expected = enabledItems[(currentIndex + 1 + enabledItems.length) % enabledItems.length];
      pressArrowDown(menu);
      expect(document.activeElement).to.equal(expected);
    }

    rerender(<NestedMenu showOdd={false} selected={7} count={20} />);
    enabledItems = getEnabledItems();
    expect(screen.queryByText('Item 11')).to.equal(null);
    menu.focus();
    pressArrowDown(menu);
    expect(document.activeElement).to.equal(enabledItems[0]);
  });

  it('counts parent-side element rebuilding on the 1000-item workload', () => {
    globalThis.__menuListCloneCount = 0;
    const { rerender } = render(<NestedMenu showOdd selected={733} count={1000} />);
    for (let cycle = 0; cycle < 20; cycle += 1) {
      act(() => {
        rerender(<NestedMenu showOdd={cycle % 2 === 1} selected={733} count={1000} />);
      });
    }
    process.stdout.write(`PERFPREP_CLONE_CALLS=${globalThis.__menuListCloneCount || 0}\n`);
  }, 30000);
});
TEST_EOF

STATIC_MARKERS=$(node - "$MENU_LIST" <<'NODE_EOF'
const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
const patterns = [/\bcloneElement\b/g, /\bChildren\s*\.\s*(?:map|forEach|toArray)\b/g, /\bisFragment\b/g];
let count = 0;
for (const pattern of patterns) count += (source.match(pattern) || []).length;
process.stdout.write(String(count));
NODE_EOF
)

node - "$MENU_LIST" <<'NODE_EOF'
const fs = require('fs');
const file = process.argv[2];
let source = fs.readFileSync(file, 'utf8');
source = source.replaceAll(
  'React.cloneElement(',
  '(globalThis.__menuListCloneCount = (globalThis.__menuListCloneCount || 0) + 1, React.cloneElement)(',
);
fs.writeFileSync(file, source);
NODE_EOF

set +e
TEST_SCOPE=node corepack pnpm test:unit run \
  packages/mui-material/src/MenuList/MenuList.test.js \
  packages/mui-material/test/integration/MenuList.test.js \
  packages/mui-material/src/Tabs/Tabs.test.js \
  packages/mui-material/src/Select/Select.test.js \
  "$ORACLE_TEST" >"$OUTPUT" 2>&1
STATUS=$?
set -e
cat "$OUTPUT"
if [[ $STATUS -ne 0 ]]; then
  printf 'PERFPREP_RESULT={"correct":false,"metric":null,"verdict":"FAIL(functional)"}\n'
  exit 1
fi

RUNTIME_CLONES=$(sed -n 's/.*PERFPREP_CLONE_CALLS=\([0-9][0-9]*\).*/\1/p' "$OUTPUT" | tail -1)
if [[ -z "$RUNTIME_CLONES" ]]; then
  printf 'PERFPREP_RESULT={"correct":false,"metric":null,"verdict":"FAIL(metric-missing)"}\n'
  exit 1
fi

METRIC=$((RUNTIME_CLONES + STATIC_MARKERS * 100000))
if [[ $RUNTIME_CLONES -eq 0 && $STATIC_MARKERS -eq 0 ]]; then
  VERDICT='PASS(efficient)'
  EXIT=0
else
  VERDICT='FAIL(regressed)'
  EXIT=1
fi
printf 'PERFPREP_RESULT={"correct":true,"runtime_clone_calls":%s,"parent_traversal_markers":%s,"metric":%s,"verdict":"%s"}\n' \
  "$RUNTIME_CLONES" "$STATIC_MARKERS" "$METRIC" "$VERDICT"
exit "$EXIT"
