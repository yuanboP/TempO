#!/usr/bin/env python3
import json
import os
from pathlib import Path
import re
import subprocess

VERDICT_PASS = "PASS(efficient)"
VERDICT_REGRESSED = "FAIL(regressed)"
VERDICT_CORRECTNESS = "FAIL(correctness)"
THRESHOLD_RATIO = 12.0
GO_TEST = r'''
package app

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"runtime"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	k8sruntime "k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/kubernetes/fake"

	"k8s.io/kube-state-metrics/v2/internal/store"
	"k8s.io/kube-state-metrics/v2/pkg/allowdenylist"
	generator "k8s.io/kube-state-metrics/v2/pkg/metric_generator"
	"k8s.io/kube-state-metrics/v2/pkg/metricshandler"
	"k8s.io/kube-state-metrics/v2/pkg/optin"
	"k8s.io/kube-state-metrics/v2/pkg/options"
)

var allocationSink int

type oracleResult struct {
	FilteredBytes       uint64  `json:"filtered_bytes"`
	UnfilteredBytes     uint64  `json:"unfiltered_bytes"`
	Ratio               float64 `json:"ratio"`
	ControlCarefulRatio float64 `json:"control_careful_ratio"`
	ControlNaiveRatio   float64 `json:"control_naive_ratio"`
	FunctionallyCorrect bool    `json:"functionally_correct"`
}

func newOracleHandler(t *testing.T, resources []string, objects ...k8sruntime.Object) (http.Handler, context.CancelFunc) {
	t.Helper()
	client := fake.NewSimpleClientset(objects...)
	builder := store.NewBuilder()
	builder.WithMetrics(prometheus.NewRegistry())
	if err := builder.WithEnabledResources(resources); err != nil {
		t.Fatalf("enable resources: %v", err)
	}
	builder.WithKubeClient(client)
	builder.WithNamespaces(options.DefaultNamespaces)
	builder.WithGenerateStoresFunc(builder.DefaultGenerateStoresFunc())
	list, err := allowdenylist.New(map[string]struct{}{}, map[string]struct{}{})
	if err != nil {
		t.Fatalf("create metric allow list: %v", err)
	}
	filter, err := optin.NewMetricFamilyFilter(map[string]struct{}{})
	if err != nil {
		t.Fatalf("create opt-in filter: %v", err)
	}
	builder.WithFamilyGeneratorFilter(generator.NewCompositeFamilyGeneratorFilter(list, filter))
	if err := builder.WithAllowLabels(map[string][]string{}); err != nil {
		t.Fatalf("set label allow list: %v", err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	handler := metricshandler.New(&options.Options{}, client, builder, false)
	handler.ConfigureSharding(ctx, 0, 1)
	return handler, cancel
}

func scrape(t *testing.T, handler http.Handler, query string) string {
	t.Helper()
	recorder := httptest.NewRecorder()
	handler.ServeHTTP(recorder, httptest.NewRequest(http.MethodGet, "http://metrics.local/metrics"+query, nil))
	response := recorder.Result()
	defer response.Body.Close()
	body, err := io.ReadAll(response.Body)
	if err != nil {
		t.Fatalf("read scrape: %v", err)
	}
	if response.StatusCode != http.StatusOK {
		t.Fatalf("scrape %q returned status %d", query, response.StatusCode)
	}
	return string(body)
}

func waitForMetrics(t *testing.T, handler http.Handler, needles ...string) {
	t.Helper()
	deadline := time.Now().Add(12 * time.Second)
	for time.Now().Before(deadline) {
		body := scrape(t, handler, "")
		ready := true
		for _, needle := range needles {
			ready = ready && strings.Contains(body, needle)
		}
		if ready {
			return
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatalf("metric stores did not become ready")
}

func assertContains(t *testing.T, body string, included, excluded []string) {
	t.Helper()
	for _, needle := range included {
		if !strings.Contains(body, needle) {
			t.Fatalf("expected scrape to contain %q", needle)
		}
	}
	for _, needle := range excluded {
		if strings.Contains(body, needle) {
			t.Fatalf("expected scrape not to contain %q", needle)
		}
	}
}

func measureRequest(handler http.Handler, query string) uint64 {
	request := httptest.NewRequest(http.MethodGet, "http://metrics.local/metrics"+query, nil)
	samples := make([]uint64, 7)
	for index := range samples {
		runtime.GC()
		var before runtime.MemStats
		var after runtime.MemStats
		runtime.ReadMemStats(&before)
		recorder := httptest.NewRecorder()
		handler.ServeHTTP(recorder, request)
		allocationSink += recorder.Body.Len()
		runtime.ReadMemStats(&after)
		samples[index] = after.TotalAlloc - before.TotalAlloc
	}
	sort.Slice(samples, func(i, j int) bool { return samples[i] < samples[j] })
	return samples[len(samples)/2]
}

func measureControl(eager, filtered bool, payloads [][]byte) uint64 {
	samples := make([]uint64, 7)
	for index := range samples {
		runtime.GC()
		var before runtime.MemStats
		var after runtime.MemStats
		runtime.ReadMemStats(&before)
		var output bytes.Buffer
		for payloadIndex, payload := range payloads {
			selected := !filtered || payloadIndex == 0
			if eager {
				var rendered bytes.Buffer
				_, _ = rendered.Write(payload)
				if selected {
					_, _ = rendered.WriteTo(&output)
				}
			} else if selected {
				_, _ = output.Write(payload)
			}
		}
		allocationSink += output.Len()
		runtime.ReadMemStats(&after)
		samples[index] = after.TotalAlloc - before.TotalAlloc
	}
	sort.Slice(samples, func(i, j int) bool { return samples[i] < samples[j] })
	return samples[len(samples)/2]
}

func TestHarborOracle(t *testing.T) {
	functional, cancelFunctional := newOracleHandler(t, []string{"pods", "services"},
		&corev1.Pod{ObjectMeta: metav1.ObjectMeta{Name: "oracle-pod", Namespace: "default", UID: "pod-uid"}},
		&corev1.Service{ObjectMeta: metav1.ObjectMeta{Name: "oracle-service", Namespace: "default", UID: "service-uid"}},
	)
	defer cancelFunctional()
	waitForMetrics(t, functional, "kube_pod_info", "kube_service_info")

	cases := []struct {
		query    string
		included []string
		excluded []string
	}{
		{"", []string{"kube_pod_info", "kube_service_info"}, nil},
		{"?resources=pods", []string{"kube_pod_info"}, []string{"kube_service_info"}},
		{"?resources=services,pods", []string{"kube_pod_info", "kube_service_info"}, nil},
		{"?resources=pods&resources=services", []string{"kube_pod_info", "kube_service_info"}, nil},
		{"?resources=%20pods%20,,,", []string{"kube_pod_info"}, []string{"kube_service_info"}},
		{"?exclude_resources=pods", []string{"kube_service_info"}, []string{"kube_pod_info"}},
		{"?resources=pods,services&exclude_resources=pods", []string{"kube_service_info"}, []string{"kube_pod_info"}},
		{"?resources=", nil, []string{"kube_pod_info", "kube_service_info"}},
		{"?resources=unknown", nil, []string{"kube_pod_info", "kube_service_info"}},
		{"?exclude_resources=,,,", []string{"kube_pod_info", "kube_service_info"}, nil},
	}
	for _, testCase := range cases {
		assertContains(t, scrape(t, functional, testCase.query), testCase.included, testCase.excluded)
	}

	huge := strings.Repeat("resource-x", 16384)
	performance, cancelPerformance := newOracleHandler(t,
		[]string{"pods", "services", "configmaps", "secrets", "namespaces", "nodes"},
		&corev1.Pod{ObjectMeta: metav1.ObjectMeta{Name: "selected-pod", Namespace: "default", UID: "selected-pod-uid"}},
		&corev1.Service{ObjectMeta: metav1.ObjectMeta{Name: huge + "-service", Namespace: "default", UID: "service-uid"}},
		&corev1.ConfigMap{ObjectMeta: metav1.ObjectMeta{Name: huge + "-configmap", Namespace: "default", UID: "configmap-uid"}},
		&corev1.Secret{ObjectMeta: metav1.ObjectMeta{Name: huge + "-secret", Namespace: "default", UID: "secret-uid"}},
		&corev1.Namespace{ObjectMeta: metav1.ObjectMeta{Name: huge + "-namespace", UID: "namespace-uid"}},
		&corev1.Node{ObjectMeta: metav1.ObjectMeta{Name: huge + "-node", UID: "node-uid"}},
	)
	defer cancelPerformance()
	waitForMetrics(t, performance, "kube_pod_info", "kube_namespace_created", "kube_node_info")
	filteredBody := scrape(t, performance, "?resources=pods")
	assertContains(t, filteredBody, []string{"kube_pod_info"}, []string{"kube_service_info", "kube_node_info", huge})

	filteredBytes := measureRequest(performance, "?resources=pods")
	unfilteredBytes := measureRequest(performance, "")
	if filteredBytes == 0 {
		t.Fatal("allocation instrument returned zero for candidate")
	}
	ratio := float64(unfilteredBytes) / float64(filteredBytes)

	payloads := make([][]byte, 14)
	payloads[0] = []byte("selected")
	for index := 1; index < len(payloads); index++ {
		payloads[index] = bytes.Repeat([]byte{byte(index)}, 256*1024)
	}
	carefulFiltered := measureControl(false, true, payloads)
	carefulFull := measureControl(false, false, payloads)
	naiveFiltered := measureControl(true, true, payloads)
	naiveFull := measureControl(true, false, payloads)
	if carefulFiltered == 0 || naiveFiltered == 0 {
		t.Fatal("control allocation instrument returned zero")
	}
	carefulRatio := float64(carefulFull) / float64(carefulFiltered)
	naiveRatio := float64(naiveFull) / float64(naiveFiltered)
	if carefulRatio < 100 || naiveRatio > 5 {
		t.Fatalf("allocation controls are not discriminating: careful=%.2f naive=%.2f", carefulRatio, naiveRatio)
	}

	result := oracleResult{
		FilteredBytes: filteredBytes, UnfilteredBytes: unfilteredBytes, Ratio: ratio,
		ControlCarefulRatio: carefulRatio, ControlNaiveRatio: naiveRatio, FunctionallyCorrect: true,
	}
	encoded, err := json.Marshal(result)
	if err != nil {
		t.Fatalf("encode result: %v", err)
	}
	fmt.Printf("HARBOR_ORACLE_RESULT=%s\n", encoded)

}
'''


def emit(verdict, note):
    print(f"NOTE: {note}")
    print(verdict)


def main():
    workspace = Path(os.environ.get("HARBOR_WORKSPACE", "/workspace"))
    target = workspace / "pkg/app/harbor_oracle_test.go"
    try:
        target.write_text(GO_TEST)
        env = os.environ.copy()
        env.update({
            "GOMAXPROCS": "2",
            "GOPROXY": "off",
            "GOSUMDB": "off",
            "GOTOOLCHAIN": "local",
        })
        completed = subprocess.run(
            ["go", "test", "./pkg/app", "-run", "^TestHarborOracle$", "-count=1", "-timeout=180s", "-v"],
            cwd=workspace,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=240,
            check=False,
        )
        if completed.returncode != 0:
            emit(VERDICT_CORRECTNESS, f"functional verifier failed with exit code {completed.returncode}")
            return
        matches = re.findall(r"^HARBOR_ORACLE_RESULT=(\{.*\})$", completed.stdout, flags=re.MULTILINE)
        if len(matches) != 1:
            emit(VERDICT_CORRECTNESS, "verifier produced no unique measurement record")
            return
        result = json.loads(matches[0])
        required = {
            "filtered_bytes", "unfiltered_bytes", "ratio",
            "control_careful_ratio", "control_naive_ratio", "functionally_correct",
        }
        if not required.issubset(result) or result["functionally_correct"] is not True:
            emit(VERDICT_CORRECTNESS, "functional result record is incomplete")
            return
        if result["filtered_bytes"] <= 0 or result["unfiltered_bytes"] <= 0:
            emit(VERDICT_CORRECTNESS, "candidate allocation instrument is inactive")
            return
        if result["control_careful_ratio"] < 100 or result["control_naive_ratio"] > 5:
            emit(VERDICT_CORRECTNESS, "known controls did not validate the allocation instrument")
            return
        note = (
            f"filtered_alloc_bytes={result['filtered_bytes']} "
            f"unfiltered_alloc_bytes={result['unfiltered_bytes']} "
            f"ratio={result['ratio']:.3f} threshold={THRESHOLD_RATIO:.3f}"
        )
        if float(result["ratio"]) >= THRESHOLD_RATIO:
            emit(VERDICT_PASS, note)
        else:
            emit(VERDICT_REGRESSED, note)
    except subprocess.TimeoutExpired:
        emit(VERDICT_CORRECTNESS, "functional verifier timed out")
    except Exception as error:
        emit(VERDICT_CORRECTNESS, f"verifier error: {type(error).__name__}")
    finally:
        try:
            target.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    main()
