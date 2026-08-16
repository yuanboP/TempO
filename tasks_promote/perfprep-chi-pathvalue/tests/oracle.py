#!/usr/bin/env python3
import json
import os
from pathlib import Path
import re
import subprocess
import sys

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}


def finish(verdict, notes):
    for note in notes:
        clean = str(note).replace("\n", " ").strip()
        if clean in VERDICTS:
            clean = "unexpected canonical verdict text"
        print(f"note={clean}")
    print(verdict)
    return 0


def instrument(repo):
    tree_path = repo / "tree.go"
    source = tree_path.read_text()
    signature = "func (n *node) FindRoute(rctx *Context, method methodTyp, path string) (*node, endpoints, http.Handler) {\n"
    if source.count(signature) != 1:
        raise RuntimeError("could not uniquely instrument node.FindRoute")
    tree_path.write_text(source.replace(signature, signature + "\toracleRecordFindRoute()\n", 1))

    (repo / "oracle_instrument.go").write_text(
        "package chi\n\n"
        "import \"sync/atomic\"\n\n"
        "var oracleFindRouteCalls int64\n\n"
        "func oracleRecordFindRoute() { atomic.AddInt64(&oracleFindRouteCalls, 1) }\n"
        "func oracleResetFindRoute() { atomic.StoreInt64(&oracleFindRouteCalls, 0) }\n"
        "func oracleReadFindRoute() int64 { return atomic.LoadInt64(&oracleFindRouteCalls) }\n"
    )

    test_source = r'''package chi

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

type oracleResult struct {
	Functional     bool     `json:"functional"`
	Errors         []string `json:"errors"`
	CarefulControl int64    `json:"careful_control"`
	NaiveControl   int64    `json:"naive_control"`
	ExpectedNaive  int64    `json:"expected_naive"`
	CandidateCalls int64    `json:"candidate_calls"`
	Threshold      int64    `json:"threshold"`
}

func oracleRequest(router http.Handler, method, target string) *httptest.ResponseRecorder {
	recorder := httptest.NewRecorder()
	request := httptest.NewRequest(method, target, nil)
	router.ServeHTTP(recorder, request)
	return recorder
}

func TestOraclePathValue(t *testing.T) {
	result := oracleResult{Functional: true, ExpectedNaive: 31, Threshold: 3}
	fail := func(format string, args ...interface{}) {
		result.Functional = false
		result.Errors = append(result.Errors, fmt.Sprintf(format, args...))
	}

	basic := NewRouter()
	basic.Get("/teams/{teamID}/users/{userID}", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "%s|%s|%s|%s", r.PathValue("teamID"), r.PathValue("userID"), r.PathValue("missing"), URLParam(r, "teamID"))
	})
	if recorder := oracleRequest(basic, "GET", "/teams/red/users/42"); recorder.Code != 200 || recorder.Body.String() != "red|42||red" {
		fail("basic route got status=%d body=%q", recorder.Code, recorder.Body.String())
	}

	nested := NewRouter()
	nested.Route("/orgs/{orgID}", func(router Router) {
		router.Get("/users/{userID}/*", func(w http.ResponseWriter, r *http.Request) {
			fmt.Fprintf(w, "%s|%s|%s|%s", r.PathValue("orgID"), r.PathValue("userID"), r.PathValue("*"), URLParam(r, "userID"))
		})
	})
	if recorder := oracleRequest(nested, "GET", "/orgs/acme/users/u7/reports/daily"); recorder.Code != 200 || recorder.Body.String() != "acme|u7|reports/daily|u7" {
		fail("nested route got status=%d body=%q", recorder.Code, recorder.Body.String())
	}

	methodPattern := NewRouter()
	methodPattern.Handle("POST /projects/{projectID}", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprint(w, r.PathValue("projectID"))
	}))
	if recorder := oracleRequest(methodPattern, "POST", "/projects/p9"); recorder.Code != 200 || recorder.Body.String() != "p9" {
		fail("method pattern got status=%d body=%q", recorder.Code, recorder.Body.String())
	}

	parts := make([]string, 0, 30)
	values := make([]string, 0, 30)
	for index := 0; index < 30; index++ {
		parts = append(parts, fmt.Sprintf("p%d/{v%d}", index, index))
		values = append(values, fmt.Sprintf("p%d/value%d", index, index))
	}
	pattern := "/" + strings.Join(parts, "/")
	target := "/" + strings.Join(values, "/")
	metricRouter := NewRouter()
	metricRouter.Get(pattern, func(w http.ResponseWriter, r *http.Request) {
		for index := 0; index < 30; index++ {
			expected := fmt.Sprintf("value%d", index)
			if actual := r.PathValue(fmt.Sprintf("v%d", index)); actual != expected {
				fail("metric parameter v%d got %q want %q", index, actual, expected)
			}
		}
		w.WriteHeader(http.StatusNoContent)
	})

	oracleResetFindRoute()
	controlContext := NewRouteContext()
	if !metricRouter.Match(controlContext, "GET", target) {
		fail("careful control did not match")
	}
	result.CarefulControl = oracleReadFindRoute()

	oracleResetFindRoute()
	for index := 0; index < 31; index++ {
		controlContext = NewRouteContext()
		if !metricRouter.Match(controlContext, "GET", target) {
			fail("naive control iteration %d did not match", index)
		}
	}
	result.NaiveControl = oracleReadFindRoute()

	oracleResetFindRoute()
	if recorder := oracleRequest(metricRouter, "GET", target); recorder.Code != http.StatusNoContent {
		fail("metric request got status=%d body=%q", recorder.Code, recorder.Body.String())
	}
	result.CandidateCalls = oracleReadFindRoute()

	encoded, err := json.Marshal(result)
	if err != nil {
		t.Fatalf("marshal result: %v", err)
	}
	fmt.Printf("ORACLE_RESULT %s\n", encoded)
}
'''
    (repo / "oracle_pathvalue_test.go").write_text(test_source)


def run():
    notes = []
    try:
        repo = Path(os.environ.get("TASK_WORKDIR", "/app")).resolve()
        if not (repo / "go.mod").is_file():
            return finish("FAIL(correctness)", [f"repository not found at {repo}"])

        legacy_go = repo / ".tools" / "go-old" / "bin" / "go"
        if not legacy_go.is_file():
            return finish("FAIL(correctness)", ["Go 1.14 compatibility toolchain is missing"])
        compatibility = subprocess.run(
            [str(legacy_go), "test", "-run", "^$", "./..."],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=80,
            env={**os.environ, "GOTOOLCHAIN": "local"},
        )
        if compatibility.returncode != 0:
            tail = " | ".join(compatibility.stdout.strip().splitlines()[-12:])
            return finish("FAIL(correctness)", [f"Go 1.14 compatibility failed: {tail}"])

        instrument(repo)
        tool_path = repo / ".tools" / "go" / "bin"
        run_env = {**os.environ, "GOTOOLCHAIN": "local"}
        if tool_path.is_dir():
            run_env["PATH"] = f"{tool_path}:{run_env.get('PATH', '')}"
        completed = subprocess.run(
            ["go", "test", "-run", "^TestOraclePathValue$", "-count=1", "-timeout=120s"],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=140,
            env=run_env,
        )
        output = completed.stdout
        matches = re.findall(r"^ORACLE_RESULT (\{.*\})$", output, re.MULTILINE)
        if completed.returncode != 0 or len(matches) != 1:
            tail = " | ".join(output.strip().splitlines()[-12:])
            return finish("FAIL(correctness)", [f"go test or oracle protocol failed: {tail}"])

        result = json.loads(matches[0])
        notes.append(
            "controls careful={careful_control} naive={naive_control} expected_naive={expected_naive}".format(**result)
        )
        if result["careful_control"] != 1 or result["naive_control"] != result["expected_naive"]:
            notes.append("counter instrumentation failed its positive controls")
            return finish("FAIL(correctness)", notes)

        if not result["functional"]:
            notes.extend(result.get("errors", []))
            return finish("FAIL(correctness)", notes)

        calls = int(result["candidate_calls"])
        threshold = int(result["threshold"])
        notes.append(f"metric=find_route_calls candidate={calls} threshold={threshold}")
        if calls > threshold:
            return finish("FAIL(regressed)", notes)
        return finish("PASS(efficient)", notes)
    except subprocess.TimeoutExpired:
        return finish("FAIL(correctness)", notes + ["inner go test timed out"])
    except Exception as exc:
        return finish("FAIL(correctness)", notes + [f"verifier error: {type(exc).__name__}: {exc}"])


if __name__ == "__main__":
    sys.exit(run())
