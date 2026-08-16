#!/bin/bash
set -Eeuo pipefail

cd "${1:-/workspace/repo/processor/lookupprocessor}"
mkdir -p lookupsource internal/source/csv

cat > lookupsource/filesourceconfig.go <<'EOF'
// Copyright The OpenTelemetry Authors
// SPDX-License-Identifier: Apache-2.0

package lookupsource

import (
    "errors"
    "time"
)

type FileSourceConfig struct {
    Path string `mapstructure:"path"`
    ReloadInterval time.Duration `mapstructure:"reload_interval"`
}

func (c FileSourceConfig) Validate() error {
    if c.Path == "" {
        return errors.New("path is required")
    }
    if c.ReloadInterval < 0 {
        return errors.New("reload_interval must not be negative")
    }
    return nil
}
EOF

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
    data map[string]any
    cancel context.CancelFunc
    wg sync.WaitGroup
}

func NewFileLookup(settings FileLookupSettings) *FileLookup {
    logger := settings.Logger
    if logger == nil {
        logger = zap.NewNop()
    }
    return &FileLookup{
        path: settings.Path,
        reloadInterval: settings.ReloadInterval,
        parse: settings.Parse,
        logger: logger,
        data: map[string]any{},
    }
}

func (f *FileLookup) load() error {
    content, err := os.ReadFile(f.path)
    if err != nil {
        return fmt.Errorf("failed to read file %q: %w", f.path, err)
    }
    data, err := f.parse(content)
    if err != nil {
        return fmt.Errorf("failed to parse file %q: %w", f.path, err)
    }
    if data == nil {
        data = map[string]any{}
    }
    f.mu.Lock()
    f.data = data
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

func (f *FileLookup) Lookup(_ context.Context, stringKey string) (any, bool, error) {
    f.mu.RLock()
    value, found := f.data[stringKey]
    f.mu.RUnlock()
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

cat > internal/source/csv/csv.go <<'EOF'
// Copyright The OpenTelemetry Authors
// SPDX-License-Identifier: Apache-2.0

package csv

import (
    "bytes"
    "context"
    encodingcsv "encoding/csv"
    "errors"
    "fmt"
    "slices"
    "strconv"
    "unicode/utf8"

    "github.com/open-telemetry/opentelemetry-collector-contrib/processor/lookupprocessor/lookupsource"
)

const sourceType = "csv"

type Config struct {
    lookupsource.FileSourceConfig `mapstructure:",squash"`
    HasHeader bool `mapstructure:"has_header"`
    Delimiter string `mapstructure:"delimiter"`
    KeyColumn string `mapstructure:"key_column"`
    KeyColumnIndex *int `mapstructure:"key_column_index"`
    ValueColumn string `mapstructure:"value_column"`
    ValueColumnIndex *int `mapstructure:"value_column_index"`
}

func (c *Config) Validate() error {
    if err := c.FileSourceConfig.Validate(); err != nil {
        return err
    }
    if len([]rune(c.Delimiter)) != 1 {
        return fmt.Errorf("delimiter must be one character")
    }
    hasKeyName := c.KeyColumn != ""
    hasKeyIndex := c.KeyColumnIndex != nil
    switch {
    case hasKeyName && hasKeyIndex:
        return errors.New("only one key column selector may be set")
    case !hasKeyName && !hasKeyIndex:
        return errors.New("a key column selector is required")
    case hasKeyName && !c.HasHeader:
        return errors.New("named key columns require a header")
    case hasKeyIndex && *c.KeyColumnIndex < 0:
        return errors.New("key column index must not be negative")
    }
    hasValueName := c.ValueColumn != ""
    hasValueIndex := c.ValueColumnIndex != nil
    switch {
    case hasValueName && hasValueIndex:
        return errors.New("only one value column selector may be set")
    case hasValueName && !c.HasHeader:
        return errors.New("named value columns require a header")
    case hasValueIndex && *c.ValueColumnIndex < 0:
        return errors.New("value column index must not be negative")
    }
    return nil
}

func NewFactory() lookupsource.SourceFactory {
    return lookupsource.NewSourceFactory(sourceType, createDefaultConfig, createSource)
}

func createDefaultConfig() lookupsource.SourceConfig {
    return &Config{HasHeader: true, Delimiter: ","}
}

func createSource(_ context.Context, settings lookupsource.CreateSettings, sourceConfig lookupsource.SourceConfig) (lookupsource.Source, error) {
    config := sourceConfig.(*Config)
    fileLookup := lookupsource.NewFileLookup(lookupsource.FileLookupSettings{
        Path: config.Path,
        ReloadInterval: config.ReloadInterval,
        Parse: makeParse(config),
        Logger: settings.TelemetrySettings.Logger,
    })
    return lookupsource.NewSource(fileLookup.Lookup, func() string { return sourceType }, fileLookup.Start, fileLookup.Shutdown), nil
}

func makeParse(config *Config) lookupsource.ParseFunc {
    delimiter, _ := utf8.DecodeRuneInString(config.Delimiter)
    valueSelected := config.ValueColumn != "" || config.ValueColumnIndex != nil
    return func(content []byte) (map[string]any, error) {
        reader := encodingcsv.NewReader(bytes.NewReader(content))
        reader.Comma = delimiter
        reader.FieldsPerRecord = -1
        records, err := reader.ReadAll()
        if err != nil {
            return nil, err
        }
        if len(records) == 0 {
            return map[string]any{}, nil
        }
        var header []string
        rows := records
        if config.HasHeader {
            header = records[0]
            rows = records[1:]
        }
        keyIndex, err := resolveColumn("key", config.KeyColumn, config.KeyColumnIndex, header)
        if err != nil {
            return nil, err
        }
        valueIndex := -1
        if valueSelected {
            valueIndex, err = resolveColumn("value", config.ValueColumn, config.ValueColumnIndex, header)
            if err != nil {
                return nil, err
            }
        }
        table := make(map[string]any, len(rows))
        for _, row := range rows {
            if keyIndex >= len(row) {
                continue
            }
            if valueSelected {
                if valueIndex >= len(row) {
                    continue
                }
                table[row[keyIndex]] = row[valueIndex]
                continue
            }
            values := make(map[string]any, len(row))
            for index, field := range row {
                if config.HasHeader && index < len(header) {
                    values[header[index]] = field
                } else {
                    values[strconv.Itoa(index)] = field
                }
            }
            table[row[keyIndex]] = values
        }
        return table, nil
    }
}

func resolveColumn(kind, name string, index *int, header []string) (int, error) {
    if index != nil {
        return *index, nil
    }
    if found := slices.Index(header, name); found >= 0 {
        return found, nil
    }
    return 0, fmt.Errorf("%s column %q not found", kind, name)
}
EOF

cat > internal/source/yaml/yaml.go <<'EOF'
// Copyright The OpenTelemetry Authors
// SPDX-License-Identifier: Apache-2.0

package yaml

import (
    "context"
    "fmt"
    "strings"
    "time"

    "go.opentelemetry.io/collector/component"
    "gopkg.in/yaml.v3"

    "github.com/open-telemetry/opentelemetry-collector-contrib/processor/lookupprocessor/lookupsource"
)

const sourceType = "yaml"

type Config struct {
    Path string `mapstructure:"path"`
    ReloadInterval time.Duration `mapstructure:"reload_interval"`
}

func (c *Config) Validate() error {
    return (lookupsource.FileSourceConfig{Path: c.Path, ReloadInterval: c.ReloadInterval}).Validate()
}

func NewFactory() lookupsource.SourceFactory {
    return lookupsource.NewSourceFactory(sourceType, createDefaultConfig, createSource)
}

func createDefaultConfig() lookupsource.SourceConfig {
    return &Config{}
}

func parse(content []byte) (map[string]any, error) {
    var data map[string]any
    if err := yaml.Unmarshal(content, &data); err != nil {
        return nil, err
    }
    return data, nil
}

func createSource(_ context.Context, settings lookupsource.CreateSettings, sourceConfig lookupsource.SourceConfig) (lookupsource.Source, error) {
    config := sourceConfig.(*Config)
    fileLookup := lookupsource.NewFileLookup(lookupsource.FileLookupSettings{
        Path: config.Path,
        ReloadInterval: config.ReloadInterval,
        Parse: parse,
        Logger: settings.TelemetrySettings.Logger,
    })
    start := func(ctx context.Context, host component.Host) error {
        err := fileLookup.Start(ctx, host)
        if err == nil {
            return nil
        }
        if strings.Contains(err.Error(), "failed to read file") {
            return fmt.Errorf("failed to read YAML file: %w", err)
        }
        return fmt.Errorf("failed to parse YAML file: %w", err)
    }
    return lookupsource.NewSource(fileLookup.Lookup, func() string { return sourceType }, start, fileLookup.Shutdown), nil
}
EOF

if ! grep -q 'internal/source/csv' factory.go; then
    sed -i '/internal\/source\/dns"/a\	"github.com/open-telemetry/opentelemetry-collector-contrib/processor/lookupprocessor/internal/source/csv"' factory.go
fi
if ! grep -q '"csv":' factory.go; then
    sed -i '/"noop": noop.NewFactory(),/a\		"csv":  csv.NewFactory(),' factory.go
fi

cat > internal/source/csv/README.md <<'EOF'
# csv Source

The CSV source supports headered and headerless files, named or zero-based column selectors, scalar values or whole-row maps, custom one-character delimiters, and optional periodic reloads through `reload_interval`.
EOF

cat > internal/source/yaml/README.md <<'EOF'
# yaml Source

The YAML source loads a flat key-value map from `path`. Set `reload_interval` to a positive duration to re-read the file periodically; zero disables reloads. Failed reloads retain the last successfully loaded data.
EOF

sed -i 's/- \[yaml\](internal\/source\/yaml\/README.md) - Key-value mappings from YAML files/- [yaml](internal\/source\/yaml\/README.md) - Key-value mappings from YAML files with optional periodic reload/' README.md
if ! grep -q '\[csv\](internal/source/csv/README.md)' README.md; then
    sed -i '/\[yaml\](internal\/source\/yaml\/README.md)/a\- [csv](internal/source/csv/README.md) - CSV mappings with optional periodic reload' README.md
fi

gofmt -w factory.go lookupsource/filelookup.go lookupsource/filesourceconfig.go internal/source/csv/csv.go internal/source/yaml/yaml.go
