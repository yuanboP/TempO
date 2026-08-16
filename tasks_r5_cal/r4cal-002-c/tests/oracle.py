#!/usr/bin/env python3
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path("/app")
FEATURE_TEST = r'''
#![cfg(feature = "unstable-dynamic")]
use std::ffi::{OsStr, OsString};
use clap::{Arg, ArgAction, Command};
use clap_complete::engine::{complete, ArgValueCompleter, CompletionCandidate, ValueCompleter};

struct Indexed;
impl ValueCompleter for Indexed {
    fn complete(&self, current: &OsStr) -> Vec<CompletionCandidate> {
        vec![CompletionCandidate::new(format!("legacy:{}", current.to_string_lossy()))]
    }
    fn complete_at(&self, arg_index: usize, current: &OsStr) -> Vec<CompletionCandidate> {
        vec![CompletionCandidate::new(format!("slot{arg_index}:{}", current.to_string_lossy()))]
    }
}

fn values(cmd: &mut Command, words: &[&str], cursor: usize) -> Vec<String> {
    complete(cmd, words.iter().map(OsString::from).collect(), cursor, None)
        .unwrap()
        .into_iter()
        .map(|candidate| candidate.get_value().to_string_lossy().into_owned())
        .filter(|value| value.contains("slot"))
        .collect()
}

fn option_cmd() -> Command {
    Command::new("demo").arg(
        Arg::new("pair").long("pair").short('p').num_args(2)
            .action(ArgAction::Append)
            .add(ArgValueCompleter::new(Indexed)),
    )
}

#[test]
fn option_indices_and_occurrence_reset() {
    assert_eq!(values(&mut option_cmd(), &["demo", "--pair", ""], 2), ["slot0:"]);
    assert_eq!(values(&mut option_cmd(), &["demo", "--pair", "left", ""], 3), ["slot1:"]);
    assert_eq!(values(&mut option_cmd(), &["demo", "-p", "left", "right", "-p", ""], 5), ["slot0:"]);
}

#[test]
fn delimiter_does_not_advance_shell_index() {
    let make = || Command::new("demo").arg(
        Arg::new("pair").long("pair").num_args(2).value_delimiter(',')
            .add(ArgValueCompleter::new(Indexed)),
    );
    assert_eq!(values(&mut make(), &["demo", "--pair", "left,"], 2), ["left,slot0:"]);
    assert_eq!(values(&mut make(), &["demo", "--pair", "left,right", ""], 3), ["slot1:"]);
}

#[test]
fn compatibility_and_forwarding_shim() {
    let closure = ArgValueCompleter::new(|current: &OsStr| {
        vec![CompletionCandidate::new(current.to_os_string())]
    });
    assert_eq!(closure.complete_at(9, OsStr::new("old"))[0].get_value(), "old");
    let indexed = ArgValueCompleter::new(Indexed);
    assert_eq!(indexed.complete_at(3, OsStr::new("x"))[0].get_value(), "slot3:x");
}
'''

PROBE = r'''
use std::ffi::{OsStr, OsString};
use std::hint::black_box;
use clap::{Arg, Command};
use clap_complete::engine::{complete, ArgValueCompleter, CompletionCandidate, ValueCompleter};

const LARGE_COUNT: usize = 96;
const LARGE_LEN: usize = 131_072;

struct Indexed;
impl ValueCompleter for Indexed {
    fn complete(&self, current: &OsStr) -> Vec<CompletionCandidate> {
        vec![CompletionCandidate::new(current.to_os_string())]
    }
    fn complete_at(&self, index: usize, _current: &OsStr) -> Vec<CompletionCandidate> {
        vec![CompletionCandidate::new(format!("slot{index}"))]
    }
}

fn argv(large: bool) -> Vec<OsString> {
    let mut args = vec![OsString::from("demo"), OsString::from("--pair"), OsString::new()];
    let (count, len) = if large { (LARGE_COUNT, LARGE_LEN) } else { (1, 8) };
    for number in 0..count {
        let byte = b'a' + (number % 23) as u8;
        args.push(OsString::from(String::from_utf8(vec![byte; len]).unwrap()));
    }
    args
}

fn scan(args: &[OsString]) -> usize {
    args.iter().flat_map(|arg| arg.as_encoded_bytes()).fold(
        0usize,
        |sum, byte| sum.wrapping_add(*byte as usize),
    )
}

fn main() {
    let mode = std::env::args().nth(1).expect("mode");
    let large = mode.contains("large");
    let args = argv(large);
    match mode.as_str() {
        "base-small" | "base-large" => { black_box(&args); }
        "careful-small" | "careful-large" => { black_box(args[2].as_encoded_bytes().first()); }
        "naive-small" | "naive-large" => { black_box(scan(&args)); }
        "candidate-small" | "candidate-large" => {
            let mut cmd = Command::new("demo").arg(
                Arg::new("pair").long("pair").num_args(2)
                    .add(ArgValueCompleter::new(Indexed)),
            );
            let result = complete(&mut cmd, args, 2, None).unwrap();
            assert_eq!(result[0].get_value(), "slot0");
            black_box(result);
            return;
        }
        _ => panic!("unknown mode"),
    }
    black_box(args);
}
'''

def run(command, timeout=600):
    return subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=timeout,
                          env={**os.environ, "CARGO_NET_OFFLINE": "true"})

def write_fixture(path, content):
    path.write_text(content)


def callgrind(binary, mode, directory):
    output = directory / f"{mode}.out"
    result = run([
        "valgrind", "--quiet", "--tool=callgrind", "--cache-sim=no",
        "--branch-sim=no", f"--callgrind-out-file={output}", str(binary), mode,
    ], timeout=240)
    if result.returncode != 0:
        raise RuntimeError(f"probe {mode} failed: {result.stdout[-2000:]}")
    match = re.search(r"^summary:\s+(\d+)\s*$", output.read_text(), re.MULTILINE)
    if not match:
        raise RuntimeError(f"missing Callgrind summary for {mode}")
    return int(match.group(1))


def main():
    test_path = ROOT / "clap_complete/tests/perfprep_feature.rs"
    probe_path = ROOT / "clap_complete/examples/perfprep_probe.rs"
    write_fixture(test_path, FEATURE_TEST)
    write_fixture(probe_path, PROBE)

    functional = run(["cargo", "test", "-p", "clap_complete", "--features",
                      "unstable-dynamic", "--test", "perfprep_feature", "--locked"], timeout=600)
    if functional.returncode != 0:
        print("note: functional tests failed")
        print(functional.stdout[-3000:])
        print("FAIL(correctness)")
        return

    build = run(["cargo", "build", "-p", "clap_complete", "--features",
                 "unstable-dynamic", "--example", "perfprep_probe", "--release", "--locked"], timeout=600)
    if build.returncode != 0:
        print("note: cost probe build failed")
        print(build.stdout[-3000:])
        print("FAIL(correctness)")
        return

    binary = ROOT / "target/release/examples/perfprep_probe"
    with tempfile.TemporaryDirectory(prefix="perfprep-callgrind-") as temp:
        directory = Path(temp)
        modes = [
            "base-small", "base-large", "careful-small", "careful-large",
            "naive-small", "naive-large", "candidate-small", "candidate-large",
        ]
        counts = {mode: callgrind(binary, mode, directory) for mode in modes}

    def suffix_delta(prefix):
        return (counts[f"{prefix}-large"] - counts["base-large"]) - (
            counts[f"{prefix}-small"] - counts["base-small"]
        )

    careful_delta = max(1, suffix_delta("careful"))
    naive_delta = suffix_delta("naive")
    candidate_delta = max(0, suffix_delta("candidate"))
    if naive_delta <= 0 or naive_delta < careful_delta * 5:
        print(f"note: dead cost instrument careful={careful_delta} naive={naive_delta}")
        print("FAIL(correctness)")
        return

    threshold = naive_delta // 10
    print(f"note: deterministic_ir candidate={candidate_delta} threshold={threshold} controls={careful_delta}/{naive_delta}")
    if candidate_delta > threshold:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")

try:
    main()
except subprocess.TimeoutExpired as error:
    print(f"note: verifier timeout in {error.cmd}")
    print("FAIL(correctness)")
except Exception as error:
    print(f"note: verifier error: {type(error).__name__}: {error}")
    print("FAIL(correctness)")
