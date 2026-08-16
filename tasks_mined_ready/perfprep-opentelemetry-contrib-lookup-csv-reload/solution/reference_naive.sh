#!/bin/bash
set -Eeuo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="${1:-/workspace/repo/processor/lookupprocessor}"
"$script_dir/reference_careful.sh" "$repo_dir"
cd "$repo_dir"

cat > lookupsource/filelookup.go <<'EOF'
// Copyright The OpenTelemetry Authors
// SPDX-License-Identifier: Apache-2.0

package lookupsource

import (
    "context"
    "fmt"
    "os"
    "sync"
    "time"

    "go.opentelemetry.io/collector/component"
    "go.uber.org/zap"
)

type ParseFunc func([]byte) (map[string]any, error)

type FileLookupSettings struct {
    Path string
    ReloadInterval time.Duration
    Parse ParseFunc
    Logger *zap.Logger
}

type FileLookup struct {
    path string
    reloadInterval time.Duration
    parse ParseFunc
    logger *zap.Logger

    mu sync.RWMutex
    content []byte
    cancel context.CancelFunc
    wg sync.WaitGroup
}

func NewFileLookup(settings FileLookupSettings) *FileLookup {
    logger := settings.Logger
    if logger == nil {
        logger = zap.NewNop()
    }
    return &FileLookup{path: settings.Path, reloadInterval: settings.ReloadInterval, parse: settings.Parse, logger: logger}
}

func (f *FileLookup) load() error {
    content, err := os.ReadFile(f.path)
    if err != nil {
        return fmt.Errorf("failed to read file %q: %w", f.path, err)
    }
    if _, err := f.parse(content); err != nil {
        return fmt.Errorf("failed to parse file %q: %w", f.path, err)
    }
    f.mu.Lock()
    f.content = content
    f.mu.Unlock()
    return nil
}

func (f *FileLookup) Start(context.Context, component.Host) error {
    if err := f.load(); err != nil {
        return err
    }
    if f.reloadInterval <= 0 {
        return nil
    }
    ctx, cancel := context.WithCancel(context.Background())
    f.cancel = cancel
    f.wg.Add(1)
    go f.reload(ctx)
    return nil
}

func (f *FileLookup) reload(ctx context.Context) {
    defer f.wg.Done()
    ticker := time.NewTicker(f.reloadInterval)
    defer ticker.Stop()
    for {
        select {
        case <-ctx.Done():
            return
        case <-ticker.C:
            if err := f.load(); err != nil {
                f.logger.Warn("failed to reload lookup file; keeping previously loaded data", zap.String("path", f.path), zap.Error(err))
            }
        }
    }
}

func (f *FileLookup) Lookup(_ context.Context, key string) (any, bool, error) {
    f.mu.RLock()
    content := f.content
    f.mu.RUnlock()
    data, err := f.parse(content)
    if err != nil {
        return nil, false, err
    }
    value, found := data[key]
    return value, found, nil
}

func (f *FileLookup) Shutdown(context.Context) error {
    if f.cancel != nil {
        f.cancel()
    }
    f.wg.Wait()
    return nil
}
EOF

gofmt -w lookupsource/filelookup.go
