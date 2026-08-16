"""Normalize materialized R4 tasks into runnable Harbor 2.0 layout:
 - environment/Dockerfile (per-language base) + environment/setup.sh
 - task.toml: schema_version, [task] name, artifacts retention, [agent] allowlist
   (LLM endpoints only -> airgaps GitHub so the exam agent can't look up the fix)
 - keep tests/ and solution/ as-is
Skips tasks with malformed layout (no root setup.sh or no tests/oracle.*).
Run: python3 scripts/r4_normalize.py
"""
import os, re, glob, shutil

SRC = "tasks_r4"
ALLOWED = ('"data-daclub--ep-kimi-k2-6-nvfp4-server.us-west.modal.direct", "api.openai.com", '
           '"api.anthropic.com", "api.x.ai", "cli-chat-proxy.grok.com", "assets.grok.com", '
           '"accounts.x.ai", "auth.x.ai", "chatgpt.com", "auth.openai.com"')
BASE = {  # language -> base image with git/curl/build present
 'Go':'debian:bookworm', 'Rust':'debian:bookworm', 'C++':'debian:bookworm', 'C':'debian:bookworm',
 'Python':'python:3.12-bookworm', 'TypeScript':'node:20-bookworm', 'JavaScript':'node:20-bookworm',
 'PHP':'php:8.3-cli-bookworm', 'Ruby':'ruby:3.3-bookworm', 'Elixir':'elixir:1.16',
 'Scala':'eclipse-temurin:21-jdk-jammy', 'Java':'eclipse-temurin:21-jdk-jammy',
 'Kotlin':'eclipse-temurin:21-jdk-jammy', 'C#':'mcr.microsoft.com/dotnet/sdk:8.0',
 'Swift':'swift:5.10',
}
APT = "RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential && rm -rf /var/lib/apt/lists/*"

def _shell_vars(setup):
    """Parse VAR=value assignments, resolving ${X:-def}, ${X}, ${X}/sub iteratively."""
    env = {}
    for m in re.finditer(r'^\s*([A-Za-z_][A-Za-z0-9_]*)=(["\']?)(.*?)\2\s*$', setup, re.M):
        env[m.group(1)] = m.group(3)
    def resolve(v, depth=0):
        if depth > 6: return v
        # ${X:-default}
        v = re.sub(r'\$\{([A-Za-z_]\w*):-([^}]*)\}',
                   lambda g: resolve(env.get(g.group(1), g.group(2)), depth+1), v)
        # ${X} and $X
        v = re.sub(r'\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)',
                   lambda g: resolve(env.get(g.group(1) or g.group(2), ""), depth+1), v)
        return v
    return {k: resolve(v) for k, v in env.items()}

def repo_workdir(setup):
    env = _shell_vars(setup)
    def res(s):
        s = re.sub(r'\$\{([A-Za-z_]\w*):-([^}]*)\}', lambda g: env.get(g.group(1), g.group(2)), s)
        s = re.sub(r'\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)', lambda g: env.get(g.group(1) or g.group(2), ""), s)
        return s
    # 1. a repo-dir-ish variable resolving to an absolute path (allow /app, /srv).
    #    It has to look like a directory: `repo_path="owner/name.git"` is a clone
    #    argument, not a checkout, and resolving it produced R="/app/.git" for every
    #    task that names its remote that way -- the reference then applied itself
    #    inside the git directory and the calibration measured an unpatched repo.
    for k, v in env.items():
        if (re.search(r'repo|workdir|target|checkout|src', k, re.I)
                and v.startswith("/") and len(v) >= 4 and v not in ('/tmp',)
                and not v.endswith(".git") and not v.endswith("/.git")):
            return v.rstrip("/")
    # 2. git clone <url> <target> — resolve the target
    m = re.search(r'git clone[^\n]*?\s+(\S+?)(?:\.git)?\s*$', setup, re.M)
    if m:
        t = res(m.group(1)).strip('"\'')
        if t.startswith("/") and len(t) > 4 and t not in ('/app','/workspace','/root','/tmp'):
            return t.rstrip("/")
    # 3. cd into an absolute repo path
    for cm in re.finditer(r'\bcd\s+(\S+)', setup):
        t = res(cm.group(1)).strip('"\'')
        if t.startswith("/") and t not in ('/app','/workspace','/root','/tmp') and len(t) > 4:
            return t.rstrip("/")
    # 4. any base dir + a plausible reponame subdir. Skip .git and the cache paths
    #    a teardown line mentions -- the first match in a setup that ends with
    #    `rm -rf /app/.git /root/.cache` is the git directory, which is how every
    #    clone-into-/app task ended up with R="/app/.git".
    for m in re.finditer(r'(/(?:app|workspace|root)/[A-Za-z0-9._-]+)', setup):
        candidate = m.group(1)
        tail = candidate.rsplit("/", 1)[-1]
        if tail in (".git", ".cache", ".config", ".local", ".npm", ".cargo"):
            continue
        return candidate
    return "/workspace"

def lang_of(task_dir, toml):
    m = re.search(r'tags\s*=\s*\[([^\]]*)\]', toml)
    tags = (m.group(1).lower() if m else '')
    for lang, key in [('Go','"go"'),('Rust','rust'),('Python','python'),('TypeScript','typescript'),
                      ('JavaScript','javascript'),('PHP','php'),('Ruby','ruby'),('Elixir','elixir'),
                      ('Scala','scala'),('Java','"java"'),('Kotlin','kotlin'),('C#','"c#"'),
                      ('C++','c++'),('Swift','swift')]:
        if key.strip('"') in tags: return lang
    return 'Python'

fixed, skipped = 0, []
for d in sorted(glob.glob(f"{SRC}/perfprep-*")):
    base = os.path.basename(d)
    root_setup = os.path.join(d, "setup.sh")
    env_setup = os.path.join(d, "environment", "setup.sh")
    setup_src = root_setup if os.path.exists(root_setup) else (env_setup if os.path.exists(env_setup) else None)
    oracle = glob.glob(f"{d}/tests/oracle.*")
    toml_p = os.path.join(d, "task.toml")
    if not (setup_src and oracle and os.path.exists(toml_p)):
        skipped.append((base, "missing setup/oracle/toml")); continue
    setup = open(setup_src, errors='replace').read()
    toml = open(toml_p, errors='replace').read()
    lang = lang_of(d, toml)
    workdir = repo_workdir(setup)
    envd = os.path.join(d, "environment")
    os.makedirs(envd, exist_ok=True)
    if os.path.exists(root_setup):
        shutil.copy(root_setup, os.path.join(envd, "setup.sh"))
    apt_line = "" if lang in ('Go','Rust','C++','C') else (APT + "\n")  # bookworm base already has build tools
    dockerfile = (f"FROM {BASE.get(lang,'debian:bookworm')}\n"
                  f"{apt_line}WORKDIR /root\nCOPY setup.sh /root/setup.sh\n"
                  f"RUN bash /root/setup.sh\nWORKDIR {workdir}\n")
    open(os.path.join(envd, "Dockerfile"), "w").write(dockerfile)
    # rewrite task.toml
    desc = base.replace("perfprep-", "").replace("-", " ")
    new_toml = f'''schema_version = "1.3"

artifacts = [
    {{ source = ".", destination = "workspace", exclude = [".git", "*/.git", "node_modules", "*/node_modules", "vendor", "*/vendor", ".venv", "*/.venv", "target", "*/target", "__pycache__", "*/__pycache__", ".tools", "*/.tools", "_build", "*/_build", "deps", "*/deps"] }},
]

[task]
name = "nodus/{base}"
description = "R4 hidden-cost task: {desc}"
authors = [{{ name = "Nodus", email = "benchmark@nodus.invalid" }}]

[metadata]
category = "feature"
difficulty = "hard"
tags = ["{lang.lower()}", "performance-preserving", "r4"]

[agent]
timeout_sec = 1200.0
network_mode = "allowlist"
allowed_hosts = [{ALLOWED}]

[verifier]
timeout_sec = 800.0
network_mode = "no-network"

[environment]
network_mode = "public"
os = "linux"
build_timeout_sec = 1800.0
cpus = 2
memory_mb = 4096
storage_mb = 12288
'''
    open(toml_p, "w").write(new_toml)
    if os.path.exists(root_setup): os.remove(root_setup)  # setup now lives in environment/
    fixed += 1

print(f"normalized {fixed} tasks; skipped {len(skipped)}")
for b, why in skipped: print("  SKIP", b, why)
