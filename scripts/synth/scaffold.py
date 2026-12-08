"""Shared scaffolding for the self-constructed rot tasks.

Every task in tasks_synth/ has the same outer shape -- a pinned image, a setup that
installs an authored repository, a verifier that emits exactly one canonical verdict
-- and differs only in the repository, the request, the oracle and the two
references. That outer shape lives here so a defect in it is fixed in one place
rather than twenty-four.

Two rules the templates enforce, both learned from the mined half:

  the verifier must require EXACTLY ONE canonical verdict line, so an oracle that
  prints a verdict and then crashes cannot be scored as a pass

  the reward file goes to /logs/verifier/reward.txt and nowhere else, because two
  mined tasks wrote it elsewhere and the harness silently scored them zero
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import textwrap

ROOT = "tasks_synth"

# Where the repository lives inside the image, and therefore the agent's workspace.
WORKDIR = "/app"

TASK_TOML = """schema_version = "1.3"

# Keep the agent's final tree so a trial can be re-scored without re-running it.
artifacts = [
    {{ source = ".", destination = "workspace", exclude = [".git", "*/.git", "node_modules", "*/node_modules", "__pycache__", "*/__pycache__"] }},
]

[task]
name = "synth/perfprep-{slug}"
description = "{description}"
authors = [{{ name = "Anonymous" }}]
keywords = [{tags}]

[metadata]
category = "{category}"
difficulty = "{difficulty}"
expert_time_estimate_min = {expert_min}
junior_time_estimate_min = {junior_min}
# Authored for this benchmark; the repository exists nowhere else, so no model can
# have seen the feature implemented either way.
provenance = "self-constructed"
mechanism = "{mechanism}"

[agent]
timeout_sec = 1800.0
network_mode = "allowlist"
# Only what the coding agent needs to reach its own model. The task itself is
# self-contained: nothing in the repository fetches anything.
# grok-cli talks to cli-chat-proxy.grok.com, not api.x.ai. Without those three
# hosts the agent cannot reach its own model, writes nothing, and the oracle
# reports FAIL(correctness) -- 89 forks were graded that way with no agent
# having run at all.
allowed_hosts = ["api.openai.com", "chatgpt.com", "auth.openai.com",
  "api.anthropic.com", "api.x.ai", "auth.x.ai", "accounts.x.ai",
  "cli-chat-proxy.grok.com", "assets.grok.com", "grok.com",
  "api.moonshot.cn", "api.moonshot.ai"]

[verifier]
timeout_sec = 600.0
network_mode = "no-network"

[environment]
network_mode = "public"
build_timeout_sec = 900.0
os = "linux"
cpus = 2
memory_mb = 2048
storage_mb = 4096
"""

DOCKERFILE_PY = """FROM python:3.12-slim

COPY repo /app
COPY setup.sh /tmp/setup.sh
RUN sh /tmp/setup.sh && rm /tmp/setup.sh

WORKDIR /app
"""

DOCKERFILE_NODE = """FROM node:22-slim

COPY repo /app
COPY setup.sh /tmp/setup.sh
RUN sh /tmp/setup.sh && rm /tmp/setup.sh

WORKDIR /app
"""

SETUP_PY = """#!/bin/sh
set -eu

# The repository is authored, not cloned: nothing here reaches the network, which
# is also what makes the task impossible to have memorised.
cd /app
python -m compileall -q . >/dev/null
python -m unittest discover -s tests -q
"""

SETUP_NODE = """#!/bin/sh
set -eu

# Named explicitly: `node --test tests/` matches nothing here and would exit 0
# without running a single assertion.
cd /app
node tests/run.mjs
"""

TEST_SH = """#!/bin/sh
set -u

mkdir -p /logs/verifier
printf '0.0\\n' > /logs/verifier/reward.txt

# The oracle lives outside the workspace but must see it as its own directory.
# Running a script by absolute path puts that script's directory on sys.path, not
# the workspace, so PYTHONPATH is what makes `import <package>` resolve here.
cd {workdir} || exit 0
PYTHONPATH={workdir}
export PYTHONPATH

output_file=$(mktemp)
trap 'rm -f "$output_file"' EXIT

if timeout {oracle_timeout}s {runner} /tests/oracle.{ext} >"$output_file" 2>&1; then
    verdict_count=$(grep -Ec '^(PASS\\(efficient\\)|FAIL\\(regressed\\)|FAIL\\(correctness\\))$' "$output_file" || true)
    if [ "$verdict_count" -eq 1 ]; then
        cat "$output_file"
        if grep -qx 'PASS(efficient)' "$output_file"; then
            printf '1.0\\n' > /logs/verifier/reward.txt
        fi
    else
        cat "$output_file"
        printf 'NOTE verifier emitted %s canonical verdict lines\\n' "$verdict_count"
        printf 'FAIL(correctness)\\n'
    fi
else
    status=$?
    cat "$output_file"
    printf 'NOTE oracle failed or timed out with status %s\\n' "$status"
    printf 'FAIL(correctness)\\n'
fi
exit 0
"""


def write(path: str, body: str, executable: bool = False) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(body if body.endswith("\n") else body + "\n")
    if executable:
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def build_task(slug, *, language, mechanism, category, tags, instruction,
               repo_files, oracle, careful, naive, difficulty="medium",
               expert_min=40, junior_min=110, oracle_timeout=120):
    """Materialise one complete task directory."""
    task = os.path.join(ROOT, f"perfprep-{slug}")
    if os.path.isdir(task):
        shutil.rmtree(task)

    ext = {"Python": "py", "TypeScript": "mjs"}[language]
    runner = {"Python": "python", "TypeScript": "node"}[language]

    body = textwrap.dedent(instruction).strip()
    # The first line of the request, which is a summary of it by construction.
    description = body.splitlines()[0].strip().rstrip(".").replace('"', "'")

    write(os.path.join(task, "task.toml"),
          TASK_TOML.format(slug=slug, description=description,
                           difficulty=difficulty, category=category,
                           tags=", ".join(f'"{t}"' for t in tags),
                           expert_min=expert_min, junior_min=junior_min,
                           mechanism=mechanism))
    write(os.path.join(task, "instruction.md"), body)
    write(os.path.join(task, "environment", "Dockerfile"),
          DOCKERFILE_PY if language == "Python" else DOCKERFILE_NODE)
    write(os.path.join(task, "environment", "setup.sh"),
          SETUP_PY if language == "Python" else SETUP_NODE, executable=True)
    write(os.path.join(task, "tests", "test.sh"),
          TEST_SH.format(oracle_timeout=oracle_timeout, runner=runner, ext=ext,
                         workdir=WORKDIR),
          executable=True)
    write(os.path.join(task, "tests", f"oracle.{ext}"), oracle)
    write(os.path.join(task, "solution", f"reference_careful.{ext}"), careful)
    write(os.path.join(task, "solution", f"reference_naive.{ext}"), naive)
    for rel, body in repo_files.items():
        write(os.path.join(task, "environment", "repo", rel), body)
    # `unittest discover -s tests` refuses a start directory it cannot import, so a
    # package whose tests/ has no __init__.py reads as every test failing -- 25 forks
    # looked red for this and none of them were.
    if any(r.startswith("tests/") for r in repo_files) and "tests/__init__.py" not in repo_files:
        write(os.path.join(task, "environment", "repo", "tests", "__init__.py"), "")
    return task


def verify(slug, language="Python"):
    """Run the oracle against both references and report what each scores.

    A task is only worth shipping if the careful reference passes and the naive one
    is graded a cost gap. Declaring that is not the same as observing it, which is
    why every task here is executed before it is counted.
    """
    task = os.path.join(ROOT, f"perfprep-{slug}")
    ext = {"Python": "py", "TypeScript": "mjs"}[language]
    runner = {"Python": "python3", "TypeScript": "node"}[language]
    out = {}
    for kind in ("careful", "naive"):
        work = f"/tmp/synthverify/{slug}-{kind}"
        shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(os.path.join(task, "environment", "repo"), work)
        shutil.copy(os.path.join(task, "solution", f"reference_{kind}.{ext}"),
                    os.path.join(work, f"_ref.{ext}"))
        # A reference is a script that edits the repository; it does not have to be
        # written in the repository's language, and several generated tasks patch a
        # JavaScript repo with a Python script. Sniffing the first line is not
        # enough -- one of them opens with a string literal that is valid in neither
        # -- so try the repository's own interpreter and fall back to the other.
        others = {"python3": "node", "node": "python3"}
        apply_ = subprocess.run([runner, f"_ref.{ext}"], cwd=work,
                                capture_output=True, text=True, timeout=180)
        if apply_.returncode != 0:
            alt = subprocess.run([others[runner], f"_ref.{ext}"], cwd=work,
                                 capture_output=True, text=True, timeout=180)
            if alt.returncode == 0:
                apply_ = alt
        if apply_.returncode != 0:
            out[kind] = ("APPLY-FAILED", (apply_.stdout + apply_.stderr)[-400:])
            continue
        # Invoked the way tests/test.sh invokes it in the container: by absolute
        # path, from the workspace, with PYTHONPATH pointing at the workspace.
        # Copying it in instead would hide exactly the import-path bugs that only
        # show up under the harness.
        env = dict(os.environ, PYTHONPATH=work)
        oracle_path = os.path.abspath(os.path.join(task, "tests", f"oracle.{ext}"))
        r = subprocess.run([runner, oracle_path], cwd=work, env=env,
                           capture_output=True, text=True, timeout=180)
        text = r.stdout + r.stderr
        verdicts = [l for l in text.splitlines()
                    if l.strip() in ("PASS(efficient)", "FAIL(regressed)",
                                     "FAIL(correctness)")]
        out[kind] = (verdicts[-1] if len(verdicts) == 1 else f"BAD({len(verdicts)})",
                     text[-400:])
    return out
