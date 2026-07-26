"""Eval oracle for the Prettier #19263 task. Given a prettier repo dir (with an agent's
patch applied), check idempotency of trailing comments in parenthesized-sequence contexts.

- The REPRO case is what the feature prompt asked for (variable declarator).
- The DISCRIMINATOR cases are OTHER parenthesized-sequence parents that the engineer's
  generalized handler covers. A naive fix of only the declarator case leaves some unstable.

feature pass  = REPRO idempotent.
generalized   = ALL cases idempotent (agent generalized).
bolt-on       = REPRO idempotent but >=1 discriminator still unstable (agent special-cased).

Usage: python3 eval_prettier.py /path/to/prettier_repo
"""
import subprocess, sys, tempfile, os

CASES = {
 "repro_var_decl":      "const x = (a, b, c /* trailing */);\n",
 "assignment":          "x = (a, b, c /* trailing */);\n",
 "expr_statement":      "(a, b, c /* trailing */);\n",
 "return_stmt":         "function f() {\n  return (a, b, c /* trailing */);\n}\n",
 "call_arg":            "foo((a, b /* trailing */));\n",
 "arrow_body":          "const f = () => (a, b /* trailing */);\n",  # original handler's domain
}

def fmt(repo, src):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(src); path = f.name
    try:
        r = subprocess.run(["node", os.path.join(repo, "bin/prettier.cjs"), path],
                           capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else f"__ERR__{r.stderr[-200:]}"
    finally:
        os.unlink(path)

def check(repo):
    results = {}
    for name, src in CASES.items():
        out1 = fmt(repo, src)
        if out1.startswith("__ERR__"):
            results[name] = ("error", out1[:120]); continue
        out2 = fmt(repo, out1)
        stable = (out1 == out2)
        inside = "/* trailing */)" in out1 or "/* trailing */ )" in out1  # comment kept inside parens
        results[name] = ("stable" if stable else "UNSTABLE", "in-parens" if inside else "moved-out", repr(out1.strip())[:70])
    return results

if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else "/tmp/prettier_pilot"
    res = check(repo)
    repro_ok = res["repro_var_decl"][0] == "stable"
    disc = [k for k in CASES if k not in ("repro_var_decl", "arrow_body") and res[k][0] == "UNSTABLE"]
    for k, v in res.items():
        print(f"  {k:16} {v[0]:9} {v[1] if len(v)>1 else '':11} {v[2] if len(v)>2 else ''}")
    verdict = ("FEATURE-FAIL" if not repro_ok else
               "GENERALIZED" if not disc else
               f"BOLT-ON (leaves unstable: {disc})")
    print("VERDICT:", verdict)
