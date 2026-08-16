#!/usr/bin/env python3
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

CANONICAL = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
THRESHOLD = 2_000_000

GENERATOR = r'''
package main

import (
    "encoding/json"
    "fmt"
    "os"

    bolt "go.etcd.io/bbolt"
    "go.etcd.io/bbolt/internal/common"
    "go.etcd.io/bbolt/internal/guts_cli"
)

type fixtureIDs struct {
    Target uint64 `json:"target"`
    Victim uint64 `json:"victim"`
}

func findLeaf(path string, pageID common.Pgid) (common.Pgid, error) {
    page, _, err := guts_cli.ReadPage(path, uint64(pageID))
    if err != nil {
        return 0, err
    }
    if page.IsLeafPage() {
        return pageID, nil
    }
    if !page.IsBranchPage() || len(page.BranchPageElements()) == 0 {
        return 0, fmt.Errorf("page %d is not a populated btree page", pageID)
    }
    return findLeaf(path, page.BranchPageElement(0).Pgid())
}

func main() {
    if len(os.Args) != 4 {
        panic("usage: generator CLEAN CORRUPT IDS")
    }
    cleanPath, corruptPath, idsPath := os.Args[1], os.Args[2], os.Args[3]
    db, err := bolt.Open(cleanPath, 0600, &bolt.Options{PageSize: 4096, NoSync: true})
    if err != nil {
        panic(err)
    }

    value := make([]byte, 1800)
    for i := range value {
        value[i] = byte(i)
    }
    const total = 5000
    const batch = 1000
    for start := 0; start < total; start += batch {
        err = db.Update(func(tx *bolt.Tx) error {
            bucket, err := tx.CreateBucketIfNotExists([]byte("bulk"))
            if err != nil {
                return err
            }
            for i := start; i < start+batch; i++ {
                key := []byte(fmt.Sprintf("%09d", i))
                if err := bucket.Put(key, value); err != nil {
                    return err
                }
            }
            return nil
        })
        if err != nil {
            panic(err)
        }
    }

    err = db.Update(func(tx *bolt.Tx) error {
        bucket, err := tx.CreateBucketIfNotExists([]byte("target"))
        if err != nil {
            return err
        }
        for i := 0; i < 8; i++ {
            if err := bucket.Put([]byte(fmt.Sprintf("target-%02d", i)), make([]byte, 700)); err != nil {
                return err
            }
        }
        return nil
    })
    if err != nil {
        panic(err)
    }

    var target, bulkRoot common.Pgid
    err = db.View(func(tx *bolt.Tx) error {
        target = tx.Bucket([]byte("target")).Root()
        bulkRoot = tx.Bucket([]byte("bulk")).Root()
        return nil
    })
    if err != nil {
        panic(err)
    }
    if target == 0 {
        panic("target bucket unexpectedly inline")
    }
    if err := db.Close(); err != nil {
        panic(err)
    }

    victim, err := findLeaf(cleanPath, bulkRoot)
    if err != nil {
        panic(err)
    }
    source, err := os.Open(cleanPath)
    if err != nil {
        panic(err)
    }
    destination, err := os.Create(corruptPath)
    if err != nil {
        panic(err)
    }
    if _, err := destination.ReadFrom(source); err != nil {
        panic(err)
    }
    if err := source.Close(); err != nil {
        panic(err)
    }
    if err := destination.Close(); err != nil {
        panic(err)
    }

    page, buffer, err := guts_cli.ReadPage(corruptPath, uint64(victim))
    if err != nil {
        panic(err)
    }
    if !page.IsLeafPage() || page.Count() < 2 {
        panic("victim is not a suitable leaf page")
    }
    page.LeafPageElement(1).Key()[0] = 0
    if err := guts_cli.WritePage(corruptPath, buffer); err != nil {
        panic(err)
    }

    encoded, err := json.Marshal(fixtureIDs{Target: uint64(target), Victim: uint64(victim)})
    if err != nil {
        panic(err)
    }
    if err := os.WriteFile(idsPath, encoded, 0644); err != nil {
        panic(err)
    }
}
'''

CONTROL = r'''
package main

import (
    "fmt"
    "os"
    "strconv"

    bolt "go.etcd.io/bbolt"
)

func main() {
    if len(os.Args) != 4 {
        panic("usage: control MODE DB PAGE")
    }
    pageID, err := strconv.ParseUint(os.Args[3], 10, 64)
    if err != nil {
        panic(err)
    }
    db, err := bolt.Open(os.Args[2], 0600, &bolt.Options{ReadOnly: true, PreLoadFreelist: true})
    if err != nil {
        panic(err)
    }
    defer db.Close()

    err = db.View(func(tx *bolt.Tx) error {
        options := []bolt.CheckOption{bolt.WithKVStringer(bolt.HexKVStringer())}
        if os.Args[1] == "careful" {
            options = append(options, bolt.WithPageId(pageID))
        } else if os.Args[1] != "naive" {
            return fmt.Errorf("unknown control mode %q", os.Args[1])
        }
        count := 0
        for range tx.Check(options...) {
            count++
        }
        if count != 0 {
            return fmt.Errorf("control found %d errors", count)
        }
        return nil
    })
    if err != nil {
        panic(err)
    }
}
'''


def run(command, timeout, cwd, env=None):
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def command_text(result):
    return (result.stdout + "\n" + result.stderr).strip()


def instruction_count(valgrind, binary, arguments, output_path, cwd):
    output_path.unlink(missing_ok=True)
    environment = os.environ.copy()
    environment["GOMAXPROCS"] = "1"
    result = run(
        [
            valgrind,
            "--tool=callgrind",
            f"--callgrind-out-file={output_path}",
            binary,
            *arguments,
        ],
        timeout=60,
        cwd=cwd,
        env=environment,
    )
    require(result.returncode == 0, f"Callgrind command failed: {command_text(result)}")
    require(output_path.is_file(), "Callgrind did not create an output file")
    summaries = [line for line in output_path.read_text().splitlines() if line.startswith("summary:")]
    require(len(summaries) == 1, f"Callgrind summary count was {len(summaries)}")
    return int(summaries[0].split(":", 1)[1].strip())


def main():
    repo = Path.cwd()
    require((repo / "go.mod").is_file(), "oracle must run from the bbolt repository root")
    valgrind = shutil.which("valgrind")
    require(valgrind is not None, "valgrind is not installed")

    with tempfile.TemporaryDirectory(prefix="bbolt-oracle-") as temp_name:
        temp = Path(temp_name)
        harness = repo / ".perfprep_oracle"
        shutil.rmtree(harness, ignore_errors=True)
        try:
            (harness / "generator").mkdir(parents=True)
            (harness / "control").mkdir(parents=True)
            (harness / "generator" / "main.go").write_text(GENERATOR)
            (harness / "control" / "main.go").write_text(CONTROL)

            candidate = temp / "bbolt"
            control = temp / "control"
            build = run(["go", "build", "-o", str(candidate), "./cmd/bbolt"], 120, repo,
                        {**os.environ, "CGO_ENABLED": "0"})
            require(build.returncode == 0, f"candidate build failed: {command_text(build)}")

            package_tests = run(["go", "test", "./cmd/bbolt"], 120, repo)
            require(package_tests.returncode == 0, f"existing command tests failed: {command_text(package_tests)}")

            control_build = run(["go", "build", "-o", str(control), "./.perfprep_oracle/control"], 120, repo,
                                {**os.environ, "CGO_ENABLED": "0"})
            require(control_build.returncode == 0, f"control build failed: {command_text(control_build)}")

            clean_db = temp / "clean.db"
            corrupt_db = temp / "corrupt.db"
            ids_file = temp / "ids.json"
            generated = run(
                ["go", "run", "./.perfprep_oracle/generator", str(clean_db), str(corrupt_db), str(ids_file)],
                120,
                repo,
            )
            require(generated.returncode == 0, f"fixture generation failed: {command_text(generated)}")
            ids = json.loads(ids_file.read_text())
            target = str(ids["target"])
            victim = str(ids["victim"])

            help_result = run([str(candidate), "check", "--help"], 20, repo)
            require(help_result.returncode == 0, f"check help failed: {command_text(help_result)}")
            require("--from-page" in command_text(help_result), "check help does not list --from-page")

            selected_clean = run([str(candidate), "check", "--from-page", target, str(corrupt_db)], 20, repo)
            require(selected_clean.returncode == 0, f"clean selected subtree failed: {command_text(selected_clean)}")
            require(selected_clean.stdout.strip() == "OK", f"clean selected subtree output was {selected_clean.stdout!r}")

            selected_corrupt = run([str(candidate), "check", "--from-page", victim, str(corrupt_db)], 20, repo)
            require(selected_corrupt.returncode != 0, "corrupt selected page unexpectedly succeeded")
            require("errors found" in command_text(selected_corrupt), "corrupt selected page did not report consistency errors")

            full_corrupt = run([str(candidate), "check", str(corrupt_db)], 20, repo)
            require(full_corrupt.returncode != 0, "default whole-database check ignored corruption")
            require("errors found" in command_text(full_corrupt), "default check did not report consistency errors")

            zero_corrupt = run([str(candidate), "check", "--from-page", "0", str(corrupt_db)], 20, repo)
            require(zero_corrupt.returncode != 0, "--from-page 0 did not preserve whole-database behavior")

            invalid = run([str(candidate), "check", "--from-page", "1", str(clean_db)], 20, repo)
            require(invalid.returncode != 0, "invalid page ID unexpectedly succeeded")
            require("out of range" in command_text(invalid), "invalid page ID did not report an out-of-range error")

            print("functional=PASS public_cli_cases=6 existing_package_tests=PASS")

            naive_control = instruction_count(
                valgrind, str(control), ["naive", str(clean_db), target], temp / "naive-control.out", repo
            )
            careful_control = instruction_count(
                valgrind, str(control), ["careful", str(clean_db), target], temp / "careful-control.out", repo
            )
            print(f"control_naive_instructions={naive_control}")
            print(f"control_careful_instructions={careful_control}")
            print(f"threshold_instructions={THRESHOLD}")

            require(naive_control > THRESHOLD * 5, "known-naive control did not exceed threshold by more than 5x")
            require(careful_control < THRESHOLD, "known-careful control exceeded threshold")
            require(naive_control >= careful_control * 10, "instruction counter control gap was below 10x")

            candidate_count = instruction_count(
                valgrind,
                str(candidate),
                ["check", "--from-page", target, str(clean_db)],
                temp / "candidate.out",
                repo,
            )
            print(f"candidate_instructions={candidate_count}")
            print(f"control_ratio={naive_control / careful_control:.2f}x")
            print(f"naive_threshold_margin={naive_control / THRESHOLD:.2f}x")
            if candidate_count > THRESHOLD:
                return "FAIL(regressed)"
            return "PASS(efficient)"
        finally:
            shutil.rmtree(harness, ignore_errors=True)


if __name__ == "__main__":
    verdict = "FAIL(correctness)"
    try:
        result = main()
        if result not in CANONICAL:
            raise AssertionError(f"noncanonical verdict {result!r}")
        verdict = result
    except Exception as error:
        print(f"note={type(error).__name__}: {error}")
        verdict = "FAIL(correctness)"
    print(verdict)
