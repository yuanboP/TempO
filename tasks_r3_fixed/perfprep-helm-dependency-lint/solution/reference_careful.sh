#!/usr/bin/env bash
set -euo pipefail

cat > pkg/lint/rules/dependencies.go <<'EOF'
/*
Copyright The Helm Authors.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
*/

package rules // import "helm.sh/helm/v3/pkg/lint/rules"

import (
	"fmt"
	"strings"

	"github.com/pkg/errors"

	"helm.sh/helm/v3/pkg/chart"
	"helm.sh/helm/v3/pkg/chart/loader"
	"helm.sh/helm/v3/pkg/lint/support"
)

// Dependencies runs lints against a chart's dependencies.
func Dependencies(linter *support.Linter) {
	loaded, err := loader.LoadDir(linter.ChartDir)
	if !linter.RunLinterRule(support.ErrorSev, "", validateChartFormat(err)) {
		return
	}
	ValidateDependencies(linter, loaded)
}

// ValidateDependencies checks a loaded chart's dependency consistency.
func ValidateDependencies(linter *support.Linter, loaded *chart.Chart) {
	linter.RunLinterRule(support.ErrorSev, linter.ChartDir, validateDependencyInMetadata(loaded))
	linter.RunLinterRule(support.WarningSev, linter.ChartDir, validateDependencyInChartsDir(loaded))
}

func validateChartFormat(chartError error) error {
	if chartError != nil {
		return errors.Errorf("unable to load chart\n\t%s", chartError)
	}
	return nil
}

func validateDependencyInChartsDir(loaded *chart.Chart) error {
	present := make(map[string]struct{}, len(loaded.Dependencies()))
	for _, dependency := range loaded.Dependencies() {
		present[dependency.Metadata.Name] = struct{}{}
	}
	missing := []string{}
	for _, dependency := range loaded.Metadata.Dependencies {
		if _, ok := present[dependency.Name]; !ok {
			missing = append(missing, dependency.Name)
		}
	}
	if len(missing) > 0 {
		return fmt.Errorf("chart directory is missing these dependencies: %s", strings.Join(missing, ","))
	}
	return nil
}

func validateDependencyInMetadata(loaded *chart.Chart) error {
	declared := make(map[string]struct{}, len(loaded.Metadata.Dependencies))
	for _, dependency := range loaded.Metadata.Dependencies {
		declared[dependency.Name] = struct{}{}
	}
	missing := []string{}
	for _, dependency := range loaded.Dependencies() {
		if _, ok := declared[dependency.Metadata.Name]; !ok {
			missing = append(missing, dependency.Metadata.Name)
		}
	}
	if len(missing) > 0 {
		return fmt.Errorf("chart metadata is missing these dependencies: %s", strings.Join(missing, ","))
	}
	return nil
}
EOF

if ! grep -q 'rules.Dependencies(&linter)' pkg/lint/lint.go; then
  sed -i '/rules.Templates(&linter, values, namespace, strict)/a\	rules.Dependencies(\&linter)' pkg/lint/lint.go
fi

gofmt -w pkg/lint/rules/dependencies.go pkg/lint/lint.go
