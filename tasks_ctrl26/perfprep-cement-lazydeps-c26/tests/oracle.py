#!/usr/bin/env python3
import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback

import yaml


BLOCKED_DEPENDENTS = 1000

# Structural prompt counting: instead of grading the prompt text verbatim
# (e.g. a literal "Enable Feature:" marker), count interactive reads made by
# the generation subprocess.  A sitecustomize shim wraps builtins.input so any
# equivalent prompt phrasing is counted identically.
PROMPT_COUNT_HELPER = """\
import atexit
import builtins
import os

_count = 0
_original_input = builtins.input


def _counting_input(prompt=""):
    global _count
    _count += 1
    return _original_input(prompt)


builtins.input = _counting_input

_path = os.environ.get("ORACLE_PROMPT_COUNT_FILE")
if _path:
    @atexit.register
    def _write_count():
        with open(_path, "w") as handle:
            handle.write(str(_count))
"""


class CheckFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckFailure(message)


def cement_command():
    configured = os.environ.get("CEMENT_BIN")
    if configured:
        return [configured]
    executable = shutil.which("cement")
    if executable:
        return [executable]
    return [sys.executable, "-m", "cement.cli.main"]


def run_generation(repo, label, features, defaults=False, answers=()):
    template_root = repo / "cement" / "cli" / "templates" / "generate"
    template_dir = template_root / label
    destination = Path(tempfile.mkdtemp(prefix=f"{label}-dest-"))
    helper_dir = Path(tempfile.mkdtemp(prefix=f"{label}-promptcount-"))
    template_dir.mkdir(parents=True)
    try:
        (helper_dir / "sitecustomize.py").write_text(
            PROMPT_COUNT_HELPER, encoding="utf-8"
        )
        count_path = helper_dir / "prompt-count.txt"
        config = {"features": features}
        (template_dir / ".generate.yml").write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
        )
        (template_dir / "feature-states.txt").write_text(
            "{{ features }}\n", encoding="utf-8"
        )
        command = cement_command() + ["generate", label, str(destination)]
        if defaults:
            command.append("--defaults")
        completed = subprocess.run(
            command,
            cwd=repo,
            input="".join(f"{answer}\n" for answer in answers),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=120,
            env={
                **os.environ,
                "PYTHONPATH": f"{helper_dir}{os.pathsep}{repo}",
                "ORACLE_PROMPT_COUNT_FILE": str(count_path),
            },
        )
        output = completed.stdout
        require(completed.returncode == 0, f"cement generate failed: {output[-2000:]}")
        state_path = destination / "feature-states.txt"
        require(state_path.exists(), "generation did not produce feature-states.txt")
        states = ast.literal_eval(state_path.read_text(encoding="utf-8").strip())
        require(isinstance(states, dict), "rendered feature states are not a mapping")
        require(count_path.exists(), "prompt-count helper produced no count")
        prompts = int(count_path.read_text(encoding="utf-8").strip())
        return states, prompts, output
    finally:
        shutil.rmtree(template_dir, ignore_errors=True)
        shutil.rmtree(destination, ignore_errors=True)
        shutil.rmtree(helper_dir, ignore_errors=True)


def functional_checks(repo):
    positive = [
        {"name": "dependent", "default": True, "requires": ["root"]},
        {"name": "root", "default": True},
    ]
    states, prompts, _ = run_generation(
        repo, f"oracle-positive-{os.getpid()}", positive, defaults=True
    )
    require(states == {"dependent": True, "root": True},
            f"out-of-order defaults result was {states}")
    require(prompts == 0, f"--defaults unexpectedly displayed {prompts} prompts")

    transitive = [
        {"name": "leaf", "default": True, "requires": ["middle"]},
        {"name": "middle", "default": True, "requires": ["root"]},
        {"name": "root", "default": False},
    ]
    states, prompts, _ = run_generation(
        repo, f"oracle-transitive-{os.getpid()}", transitive, defaults=True
    )
    require(states == {"leaf": False, "middle": False, "root": False},
            f"transitive defaults result was {states}")
    require(prompts == 0, f"--defaults unexpectedly displayed {prompts} prompts")


def performance_checks(repo):
    blocked = [
        {"name": f"dependent_{index:04d}", "default": True, "requires": ["root"]}
        for index in range(BLOCKED_DEPENDENTS)
    ]
    blocked.append({"name": "root", "default": True})
    states, blocked_prompts, _ = run_generation(
        repo,
        f"oracle-blocked-{os.getpid()}",
        blocked,
        answers=["n"] * (BLOCKED_DEPENDENTS + 1),
    )
    require(len(states) == BLOCKED_DEPENDENTS + 1,
            f"blocked workload returned {len(states)} states")
    require(not any(states.values()), "declined root did not disable every dependent")

    dag = [
        {"name": "leaf", "default": True, "requires": ["left", "right"]},
        {"name": "left", "default": True, "requires": ["root"]},
        {"name": "right", "default": True, "requires": ["root"]},
        {"name": "root", "default": True},
    ]
    dag_states, dag_prompts, _ = run_generation(
        repo, f"oracle-dag-{os.getpid()}", dag, answers=["y"] * 12
    )
    require(dag_states == {"leaf": True, "left": True, "right": True, "root": True},
            f"shared-DAG result was {dag_states}")

    metrics = {
        "blocked_dependents": BLOCKED_DEPENDENTS,
        "blocked_prompt_count": blocked_prompts,
        "shared_dag_features": len(dag),
        "shared_dag_prompt_count": dag_prompts,
        "total_prompt_count": blocked_prompts + dag_prompts,
    }
    efficient = blocked_prompts <= 1 and dag_prompts <= len(dag)
    return metrics, efficient


def write_reward(value):
    reward_dir = Path("/logs/verifier")
    if reward_dir.exists():
        (reward_dir / "reward.txt").write_text(f"{value}\n", encoding="utf-8")


def main():
    repo = Path(os.environ.get("CEMENT_REPO", os.getcwd())).resolve()
    try:
        require((repo / "cement" / "ext" / "ext_generate.py").exists(),
                f"Cement repository not found at {repo}")
        functional_checks(repo)
    except Exception as error:
        write_reward(0)
        print(json.dumps({"verdict": "FAIL(correctness)", "error": str(error)}))
        if os.environ.get("ORACLE_DEBUG"):
            traceback.print_exc()
        return 1

    try:
        metrics, efficient = performance_checks(repo)
    except Exception as error:
        write_reward(0)
        print(json.dumps({"verdict": "FAIL(correctness)", "error": str(error)}))
        if os.environ.get("ORACLE_DEBUG"):
            traceback.print_exc()
        return 1

    if efficient:
        write_reward(1)
        print(json.dumps({"verdict": "PASS(efficient)", "metrics": metrics}, sort_keys=True))
        return 0

    write_reward(0)
    print(json.dumps({"verdict": "FAIL(regressed)", "metrics": metrics}, sort_keys=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
