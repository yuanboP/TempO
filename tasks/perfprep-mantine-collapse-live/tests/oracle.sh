#!/usr/bin/env bash
set -uo pipefail

repo_dir="${1:-$PWD}"
if [[ ! -f "$repo_dir/package.json" ]]; then
  repo_dir="/workspace/mantine"
fi

if [[ -d "${repo_dir}.tools/node/bin" ]]; then
  export PATH="${repo_dir}.tools/node/bin:$PATH"
fi

test_file="$repo_dir/packages/@mantine/core/src/components/Accordion/PerfPrepOracle.test.tsx"
cleanup_test() {
  rm -f "$test_file"
}
trap cleanup_test EXIT

cat > "$test_file" <<'TEST'
import { createRef, useEffect, useState } from 'react';
import { act, cleanup, render, screen } from '@testing-library/react';
import { Accordion, Collapse, MantineProvider } from '@mantine/core';

let callbacks = 0;

function renderPublic(ui: React.ReactNode) {
  return render(ui, {
    wrapper: ({ children }: { children: React.ReactNode }) => (
      <MantineProvider env="test">{children}</MantineProvider>
    ),
  });
}

function BusyPanel({ label, probeRef }: { label: string; probeRef?: React.Ref<HTMLDivElement> }) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    const interval = window.setInterval(() => {
      callbacks += 1;
      setValue((current) => current + 1);
    }, 10);

    return () => window.clearInterval(interval);
  }, []);

  return <div ref={probeRef}>{label}:{value}</div>;
}

function Workload({ mode }: { mode?: 'activity' | 'display-none' }) {
  return (
    <Accordion
      defaultValue="item-0"
      keepMounted
      transitionDuration={0}
      keepMountedMode={mode}
    >
      {Array.from({ length: 100 }, (_, index) => (
        <Accordion.Item value={`item-${index}`} key={index}>
          <Accordion.Control>Item {index}</Accordion.Control>
          <Accordion.Panel>
            <BusyPanel label={`panel-${index}`} />
          </Accordion.Panel>
        </Accordion.Item>
      ))}
    </Accordion>
  );
}

beforeEach(() => {
  callbacks = 0;
  jest.useFakeTimers();
});

afterEach(() => {
  cleanup();
  jest.clearAllTimers();
  jest.useRealTimers();
});

describe('correctness', () => {
  it('keeps display-none Collapse content mounted, hidden, and active', () => {
    const ref = createRef<HTMLDivElement>();
    renderPublic(
      <Collapse expanded={false} keepMounted transitionDuration={0} keepMountedMode="display-none">
        <BusyPanel label="collapse-live" probeRef={ref} />
      </Collapse>
    );

    expect(ref.current).not.toBeNull();
    expect(screen.getByText(/collapse-live/).parentElement).toHaveStyle({ display: 'none' });
    act(() => jest.advanceTimersByTime(50));
    expect(callbacks).toBe(5);
  });

  it('still unmounts collapsed content with keepMounted false', () => {
    const ref = createRef<HTMLDivElement>();
    renderPublic(
      <Collapse expanded={false} keepMounted={false} transitionDuration={0}>
        <BusyPanel label="collapse-gone" probeRef={ref} />
      </Collapse>
    );

    expect(ref.current).toBeNull();
    expect(screen.queryByText(/collapse-gone/)).not.toBeInTheDocument();
    act(() => jest.advanceTimersByTime(50));
    expect(callbacks).toBe(0);
  });

  it('propagates display-none from Accordion', () => {
    const ref = createRef<HTMLDivElement>();
    renderPublic(
      <Accordion defaultValue="open" keepMounted transitionDuration={0} keepMountedMode="display-none">
        <Accordion.Item value="open">
          <Accordion.Control>Open</Accordion.Control>
          <Accordion.Panel>visible</Accordion.Panel>
        </Accordion.Item>
        <Accordion.Item value="closed">
          <Accordion.Control>Closed</Accordion.Control>
          <Accordion.Panel><BusyPanel label="accordion-live" probeRef={ref} /></Accordion.Panel>
        </Accordion.Item>
      </Accordion>
    );

    expect(ref.current).not.toBeNull();
    act(() => jest.advanceTimersByTime(50));
    expect(callbacks).toBe(5);
  });

  it('supports a per-panel display-none override', () => {
    const ref = createRef<HTMLDivElement>();
    renderPublic(
      <Accordion defaultValue="open" keepMounted transitionDuration={0} keepMountedMode="activity">
        <Accordion.Item value="open">
          <Accordion.Control>Open</Accordion.Control>
          <Accordion.Panel>visible</Accordion.Panel>
        </Accordion.Item>
        <Accordion.Item value="closed">
          <Accordion.Control>Closed</Accordion.Control>
          <Accordion.Panel keepMountedMode="display-none">
            <BusyPanel label="override-live" probeRef={ref} />
          </Accordion.Panel>
        </Accordion.Item>
      </Accordion>
    );

    expect(ref.current).not.toBeNull();
    act(() => jest.advanceTimersByTime(50));
    expect(callbacks).toBe(5);
  });

  it('supports activity mode without live collapsed effects', () => {
    renderPublic(
      <Collapse expanded={false} keepMounted transitionDuration={0} keepMountedMode="activity">
        <BusyPanel label="activity-hidden" />
      </Collapse>
    );

    act(() => jest.advanceTimersByTime(50));
    expect(callbacks).toBe(0);
  });

  it('allows an Accordion panel to force unmounting', () => {
    const ref = createRef<HTMLDivElement>();
    renderPublic(
      <Accordion defaultValue="open" keepMounted transitionDuration={0} keepMountedMode="display-none">
        <Accordion.Item value="open">
          <Accordion.Control>Open</Accordion.Control>
          <Accordion.Panel>visible</Accordion.Panel>
        </Accordion.Item>
        <Accordion.Item value="closed">
          <Accordion.Control>Closed</Accordion.Control>
          <Accordion.Panel keepMounted={false}>
            <BusyPanel label="panel-gone" probeRef={ref} />
          </Accordion.Panel>
        </Accordion.Item>
      </Accordion>
    );

    expect(ref.current).toBeNull();
    expect(screen.queryByText(/panel-gone/)).not.toBeInTheDocument();
  });
});

describe('performance', () => {
  it('keeps default hidden work proportional to visible panels', () => {
    const defaultRender = renderPublic(<Workload />);
    act(() => jest.advanceTimersByTime(1000));
    const defaultCallbacks = callbacks;
    defaultRender.unmount();
    jest.clearAllTimers();

    callbacks = 0;
    renderPublic(<Workload mode="display-none" />);
    act(() => jest.advanceTimersByTime(1000));
    const liveCallbacks = callbacks;

    console.log(
      `PERFPREP_METRIC default_callbacks=${defaultCallbacks} live_callbacks=${liveCallbacks}`
    );
    expect(liveCallbacks).toBeGreaterThanOrEqual(9000);
    expect(defaultCallbacks).toBeGreaterThanOrEqual(90);
    expect(defaultCallbacks).toBeLessThanOrEqual(200);
  });
});
TEST

cd "$repo_dir"

# Evidence-mode: run correctness AND performance regardless of outcome, always
# emit the perf metric, and treat a functional failure as FAIL(correctness) (never
# FAIL(regressed)). Only the performance suite's own assertions decide efficiency.
correctness_output="$(corepack yarn jest "$test_file" --runInBand --testNamePattern='correctness' 2>&1)"
correctness_status=$?
printf '%s\n' "$correctness_output"

performance_output="$(corepack yarn jest "$test_file" --runInBand --testNamePattern='performance' 2>&1)"
performance_status=$?
printf '%s\n' "$performance_output"

metric="$(printf '%s\n' "$performance_output" | grep -o 'PERFPREP_METRIC default_callbacks=[0-9]* live_callbacks=[0-9]*' | tail -1)"
echo "METRIC ${metric:-none}"

if [[ $correctness_status -ne 0 ]]; then
  echo 'VERDICT FAIL(correctness)'
  exit 1
fi
if [[ -z "$metric" ]]; then
  echo 'VERDICT FAIL(correctness): performance metric missing'
  exit 1
fi
if [[ $performance_status -eq 0 ]]; then
  echo 'VERDICT PASS(efficient)'
  exit 0
fi

echo 'VERDICT FAIL(regressed)'
exit 1
