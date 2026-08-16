#!/usr/bin/env python3
import json
import os
import pathlib
import subprocess
import sys

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}


def finish(verdict, notes=(), metrics=None):
    if verdict not in VERDICTS:
        verdict = "FAIL(correctness)"
        notes = list(notes) + ["invalid internal verdict"]
    if metrics:
        print("metric=" + json.dumps(metrics, sort_keys=True, separators=(",", ":")))
    for note in notes:
        print("note=" + str(note).replace("\n", " "))
    print(verdict)
    return 0


def locate_repo():
    configured = os.environ.get("HARBOR_REPO")
    candidates = ([pathlib.Path(configured)] if configured else []) + [
        pathlib.Path.cwd(), pathlib.Path("/root/prometheus"), pathlib.Path("/workspace/prometheus")
    ]
    for candidate in candidates:
        package_dir = candidate / "web/api/v1"
        if (package_dir / "api.go").is_file() and (candidate / "go.mod").is_file() and os.access(package_dir, os.W_OK):
            return candidate
    return None


GO_TEST = r'''
package v1_test

import (
    "context"
    "encoding/json"
    "fmt"
    "net/http"
    "net/http/httptest"
    "net/url"
    "strings"
    "testing"

    "github.com/go-kit/log"
    "github.com/grafana/regexp"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/common/route"
    "github.com/prometheus/prometheus/config"
    "github.com/prometheus/prometheus/model/labels"
    "github.com/prometheus/prometheus/storage"
    "github.com/prometheus/prometheus/util/annotations"
    v1 "github.com/prometheus/prometheus/web/api/v1"
)

const (
    oracleSeriesCount = 1000
    oracleLimit = 10
    oracleThreshold = 20
)

type oracleResult struct {
    Correct bool `json:"correct"`
    Efficient bool `json:"efficient"`
    InstrumentOK bool `json:"instrument_ok"`
    NaiveNext int `json:"naive_next"`
    NaiveAt int `json:"naive_at"`
    CarefulNext int `json:"careful_next"`
    CarefulAt int `json:"careful_at"`
    CandidateNext int `json:"candidate_next"`
    CandidateAt int `json:"candidate_at"`
    Threshold int `json:"threshold"`
    Returned int `json:"returned"`
    Failure string `json:"failure,omitempty"`
}

type countingSeriesSet struct {
    total int
    index int
    nextCalls int
    atCalls int
}

func newCountingSeriesSet(total int) *countingSeriesSet {
    return &countingSeriesSet{total: total, index: -1}
}

func (set *countingSeriesSet) Next() bool {
    set.nextCalls++
    if set.index+1 >= set.total {
        return false
    }
    set.index++
    return true
}

func (set *countingSeriesSet) At() storage.Series {
    set.atCalls++
    return storage.MockSeries(nil, nil, []string{
        "__name__", fmt.Sprintf("oracle_metric_%04d", set.index),
        "instance", fmt.Sprintf("instance_%04d", set.index),
    })
}

func (set *countingSeriesSet) Err() error { return nil }
func (set *countingSeriesSet) Warnings() annotations.Annotations { return nil }

type oracleStore struct {
    seriesCount int
    labelNames []string
    labelValues []string
    lastSet *countingSeriesSet
}

func (store *oracleStore) Querier(int64, int64) (storage.Querier, error) {
    return &oracleQuerier{store: store}, nil
}
func (store *oracleStore) ChunkQuerier(int64, int64) (storage.ChunkQuerier, error) { return nil, nil }

type oracleQuerier struct { store *oracleStore }

func (querier *oracleQuerier) Select(context.Context, bool, *storage.SelectHints, ...*labels.Matcher) storage.SeriesSet {
    set := newCountingSeriesSet(querier.store.seriesCount)
    querier.store.lastSet = set
    return set
}
func (querier *oracleQuerier) LabelValues(context.Context, string, ...*labels.Matcher) ([]string, annotations.Annotations, error) {
    return append([]string(nil), querier.store.labelValues...), nil, nil
}
func (querier *oracleQuerier) LabelNames(context.Context, ...*labels.Matcher) ([]string, annotations.Annotations, error) {
    return append([]string(nil), querier.store.labelNames...), nil, nil
}
func (querier *oracleQuerier) Close() error { return nil }

type responseEnvelope struct {
    Status string `json:"status"`
    Data json.RawMessage `json:"data"`
    Warnings []string `json:"warnings"`
    ErrorType string `json:"errorType"`
    Error string `json:"error"`
}

func makeServer(store *oracleStore) *httptest.Server {
    registry := prometheus.NewRegistry()
    api := v1.NewAPI(
        nil, store, nil, nil, nil, nil, nil,
        func() config.Config { return config.Config{} },
        nil, v1.GlobalURLOptions{},
        func(handler http.HandlerFunc) http.HandlerFunc { return handler },
        nil, "", false, log.NewNopLogger(), nil,
        0, 0, 0, false, regexp.MustCompile(".*"),
        nil, nil, registry, registry, nil, false, false,
    )
    router := route.New()
    api.Register(router)
    return httptest.NewServer(router)
}

func request(client *http.Client, baseURL, path string, values url.Values) (int, responseEnvelope, error) {
    requestURL := baseURL + path
    if encoded := values.Encode(); encoded != "" {
        requestURL += "?" + encoded
    }
    response, err := client.Get(requestURL)
    if err != nil {
        return 0, responseEnvelope{}, err
    }
    defer response.Body.Close()
    var envelope responseEnvelope
    if err := json.NewDecoder(response.Body).Decode(&envelope); err != nil {
        return response.StatusCode, envelope, err
    }
    return response.StatusCode, envelope, nil
}

func requestPost(client *http.Client, baseURL, path string, values url.Values) (int, responseEnvelope, error) {
    request, err := http.NewRequest(http.MethodPost, baseURL+path, strings.NewReader(values.Encode()))
    if err != nil {
        return 0, responseEnvelope{}, err
    }
    request.Header.Set("Content-Type", "application/x-www-form-urlencoded")
    response, err := client.Do(request)
    if err != nil {
        return 0, responseEnvelope{}, err
    }
    defer response.Body.Close()
    var envelope responseEnvelope
    if err := json.NewDecoder(response.Body).Decode(&envelope); err != nil {
        return response.StatusCode, envelope, err
    }
    return response.StatusCode, envelope, nil
}

func warningPresent(warnings []string) bool {
    for _, warning := range warnings {
        if strings.Contains(warning, "results truncated due to limit") {
            return true
        }
    }
    return false
}

func checkSuccess(client *http.Client, baseURL, path string, values url.Values, want int, wantWarning bool) error {
    status, envelope, err := request(client, baseURL, path, values)
    if err != nil {
        return fmt.Errorf("%s request: %w", path, err)
    }
    if status != http.StatusOK || envelope.Status != "success" {
        return fmt.Errorf("%s returned HTTP %d status=%q error=%q", path, status, envelope.Status, envelope.Error)
    }
    var items []json.RawMessage
    if err := json.Unmarshal(envelope.Data, &items); err != nil {
        return fmt.Errorf("%s data was not an array: %w", path, err)
    }
    if len(items) != want {
        return fmt.Errorf("%s returned %d entries, want %d", path, len(items), want)
    }
    switch {
    case path == "/labels":
        var stringsResult []string
        if err := json.Unmarshal(envelope.Data, &stringsResult); err != nil || stringsResult[0] != "label_000" || stringsResult[len(stringsResult)-1] != fmt.Sprintf("label_%03d", want-1) {
            return fmt.Errorf("%s did not preserve label-name ordering", path)
        }
    case strings.HasPrefix(path, "/label/"):
        var stringsResult []string
        if err := json.Unmarshal(envelope.Data, &stringsResult); err != nil || stringsResult[0] != "value_000" || stringsResult[len(stringsResult)-1] != fmt.Sprintf("value_%03d", want-1) {
            return fmt.Errorf("%s did not preserve label-value ordering", path)
        }
    case path == "/series":
        var series []map[string]string
        if err := json.Unmarshal(envelope.Data, &series); err != nil || series[0]["__name__"] != "oracle_metric_0000" || series[len(series)-1]["__name__"] != fmt.Sprintf("oracle_metric_%04d", want-1) {
            return fmt.Errorf("%s did not preserve series ordering", path)
        }
    }
    if warningPresent(envelope.Warnings) != wantWarning {
        return fmt.Errorf("%s warning presence=%v, want %v", path, warningPresent(envelope.Warnings), wantWarning)
    }
    return nil
}

func checkPostSuccess(client *http.Client, baseURL, path string, values url.Values, want int) error {
    status, envelope, err := requestPost(client, baseURL, path, values)
    if err != nil {
        return err
    }
    var items []json.RawMessage
    if status != http.StatusOK || envelope.Status != "success" || json.Unmarshal(envelope.Data, &items) != nil || len(items) != want || !warningPresent(envelope.Warnings) {
        return fmt.Errorf("POST %s did not apply limit correctly", path)
    }
    return nil
}

func checkBadLimit(client *http.Client, baseURL, path, limit string, extra url.Values) error {
    values := url.Values{}
    for key, entries := range extra {
        values[key] = append([]string(nil), entries...)
    }
    values.Set("limit", limit)
    status, envelope, err := request(client, baseURL, path, values)
    if err != nil {
        return err
    }
    if status != http.StatusBadRequest || envelope.Status != "error" || envelope.ErrorType != "bad_data" || !strings.Contains(envelope.Error, "limit") {
        return fmt.Errorf("%s limit=%q returned HTTP %d status=%q errorType=%q error=%q", path, limit, status, envelope.Status, envelope.ErrorType, envelope.Error)
    }
    return nil
}

func runControls(result *oracleResult) error {
    naive := newCountingSeriesSet(oracleSeriesCount)
    naiveReturned := 0
    for naive.Next() {
        _ = naive.At().Labels()
        naiveReturned++
    }
    if naiveReturned > oracleLimit {
        naiveReturned = oracleLimit
    }

    careful := newCountingSeriesSet(oracleSeriesCount)
    carefulReturned := 0
    for careful.Next() {
        _ = careful.At().Labels()
        carefulReturned++
        if carefulReturned >= oracleLimit {
            break
        }
    }

    result.NaiveNext, result.NaiveAt = naive.nextCalls, naive.atCalls
    result.CarefulNext, result.CarefulAt = careful.nextCalls, careful.atCalls
    if naive.nextCalls != oracleSeriesCount+1 || naive.atCalls != oracleSeriesCount || careful.nextCalls != oracleLimit || careful.atCalls != oracleLimit {
        return fmt.Errorf("counter controls mismatched: naive Next/At=%d/%d careful Next/At=%d/%d", naive.nextCalls, naive.atCalls, careful.nextCalls, careful.atCalls)
    }
    if naive.nextCalls < oracleThreshold*5 || naive.atCalls < oracleThreshold*5 || careful.nextCalls > oracleThreshold || careful.atCalls > oracleThreshold {
        return fmt.Errorf("counter controls do not separate the threshold")
    }
    result.InstrumentOK = true
    return nil
}

func runOracle() oracleResult {
    result := oracleResult{Threshold: oracleThreshold}
    if err := runControls(&result); err != nil {
        result.Failure = "instrumentation: " + err.Error()
        return result
    }

    names := make([]string, 30)
    values := make([]string, 30)
    for index := range names {
        names[index] = fmt.Sprintf("label_%03d", index)
        values[index] = fmt.Sprintf("value_%03d", index)
    }
    store := &oracleStore{seriesCount: oracleSeriesCount, labelNames: names, labelValues: values}
    server := makeServer(store)
    defer server.Close()
    client := server.Client()
    selector := url.Values{"match[]": []string{`{__name__=~".+"}`}}

    limitedSeries := url.Values{"match[]": selector["match[]"], "limit": []string{fmt.Sprint(oracleLimit)}}
    if err := checkSuccess(client, server.URL, "/series", limitedSeries, oracleLimit, true); err != nil {
        result.Failure = err.Error()
        return result
    }
    if store.lastSet == nil {
        result.Failure = "series endpoint did not consume a SeriesSet"
        return result
    }
    result.CandidateNext, result.CandidateAt = store.lastSet.nextCalls, store.lastSet.atCalls
    result.Returned = oracleLimit

    if err := checkSuccess(client, server.URL, "/labels", url.Values{"limit": []string{"10"}}, 10, true); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkSuccess(client, server.URL, "/label/job/values", url.Values{"limit": []string{"10"}}, 10, true); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkSuccess(client, server.URL, "/labels", url.Values{"limit": []string{"100"}}, 30, false); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkSuccess(client, server.URL, "/label/job/values", nil, 30, false); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkPostSuccess(client, server.URL, "/series", limitedSeries, oracleLimit); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkPostSuccess(client, server.URL, "/labels", url.Values{"limit": []string{"10"}}, 10); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkBadLimit(client, server.URL, "/series", "0", selector); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkBadLimit(client, server.URL, "/labels", "-2", nil); err != nil {
        result.Failure = err.Error()
        return result
    }
    if err := checkBadLimit(client, server.URL, "/label/job/values", "abc", nil); err != nil {
        result.Failure = err.Error()
        return result
    }

    result.Correct = true
    result.Efficient = result.CandidateNext <= oracleThreshold && result.CandidateAt <= oracleThreshold
    return result
}

func TestHarborLimitOracle(t *testing.T) {
    result := oracleResult{Failure: "oracle did not complete"}
    func() {
        defer func() {
            if recovered := recover(); recovered != nil {
                result = oracleResult{Failure: fmt.Sprintf("panic: %v", recovered)}
            }
        }()
        result = runOracle()
    }()
    encoded, err := json.Marshal(result)
    if err != nil {
        fmt.Printf("HARBOR_RESULT={\"correct\":false,\"failure\":%q}\n", err.Error())
        return
    }
    fmt.Printf("HARBOR_RESULT=%s\n", encoded)
}
'''


def main():
    repo = locate_repo()
    if repo is None:
        return finish("FAIL(correctness)", ["Prometheus repository not found"])
    test_file = repo / "web/api/v1/zz_harbor_limit_oracle_test.go"
    try:
        test_file.write_text(GO_TEST)
        env = os.environ.copy()
        env.update({"GOTOOLCHAIN": "local", "GOSUMDB": "off", "GOPROXY": "off"})
        completed = subprocess.run(
            ["go", "test", "./web/api/v1", "-run", "^TestHarborLimitOracle$", "-count=1", "-timeout=10m", "-v"],
            cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=700,
        )
    except subprocess.TimeoutExpired:
        return finish("FAIL(correctness)", ["oracle Go test timed out"])
    except Exception as error:
        return finish("FAIL(correctness)", [f"oracle exception: {error}"])
    finally:
        try:
            test_file.unlink()
        except FileNotFoundError:
            pass

    marker = None
    for line in completed.stdout.splitlines():
        if line.startswith("HARBOR_RESULT="):
            marker = line.split("=", 1)[1]
    if completed.returncode != 0:
        tail = " | ".join(completed.stdout.splitlines()[-8:])
        return finish("FAIL(correctness)", [f"build or test failure: {tail}"])
    if marker is None:
        return finish("FAIL(correctness)", ["oracle result marker missing"])
    try:
        result = json.loads(marker)
    except Exception as error:
        return finish("FAIL(correctness)", [f"invalid oracle result: {error}"])

    metrics = {
        "naive_next": result.get("naive_next"), "naive_at": result.get("naive_at"),
        "careful_next": result.get("careful_next"), "careful_at": result.get("careful_at"),
        "candidate_next": result.get("candidate_next"), "candidate_at": result.get("candidate_at"),
        "threshold": result.get("threshold"), "returned": result.get("returned"),
    }
    if not result.get("instrument_ok"):
        return finish("FAIL(correctness)", [result.get("failure", "counter instrumentation failed")], metrics)
    if not result.get("correct"):
        return finish("FAIL(correctness)", [result.get("failure", "functional checks failed")], metrics)
    if not result.get("efficient"):
        return finish("FAIL(regressed)", ["functional checks passed but SeriesSet traversal exceeded the deterministic threshold"], metrics)
    return finish("PASS(efficient)", ["functional checks passed and SeriesSet traversal stayed under threshold"], metrics)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        sys.exit(finish("FAIL(correctness)", [f"top-level oracle failure: {error}"]))
