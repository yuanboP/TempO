"""Split each trajectory into five stages and extract candidate cost-signal
lines, so a coder reads ~2KB per trial instead of 500KB.

Stages follow SlopCodeBench's checkpoint framing but are defined over the
agent's own actions: Plan = before the first file write; Early/Mid/Late =
thirds of the editing span; Final = after the last write.
"""
import json, os, re, glob

CUES = re.compile(
    r'\b(cach\w+|memo(?:ize|ised|ized|ization)\w*|O\(n|quadratic|linear scan|'
    r'hot path|per[- ]call|recompil\w+|precompil\w+|batch\w+|index(?:ed|ing)?\b|'
    r'lookup|allocat\w+|materiali[sz]\w+|round[- ]trip|N\+1|efficien\w+|'
    r'perform\w+|overhead|expensive|slow(?:er|ly|down)?\b|reuse|redundant|'
    r'duplicat\w+|idempoten\w+|repeated\w*|twice|per[- ]construction|'
    r'unconditional\w*|optimi[sz]\w+|eager\w*|lazily|lazy)\b', re.I)

# The efficient mechanism each task hides, by its name in that repository.
# Cost *vocabulary* alone misses the strongest evidence the protocol asks for:
# an agent that greps for `clients_index` has demonstrably gone looking for the
# mechanism without ever using a cost word. Named symbols only -- never a term
# the task instruction itself supplies.
MECH = {
 'redis-client-unblock':      r'clients_index|\brax\b|lookupClientByID|raxFind|raxInsert',
 'lodash-by-iteratee':        r'SetCache|cacheIndexOf|cachePush|baseIndexOf|arrayIncludesWith',
 'crystal-pg-codec-lookup':   r'pgCodecMetaLookup|knownCodecByName|codecByClassId\w*|'
                              r'resourceByCodecCache\w*|walkCodec',
 'vue-stable-scoped-slots':   r'\$stable|\$hasNormal|needsForceUpdate|hasDynamicScopedSlot|'
                              r'_normalized|normalizeScopedSlots|contentHashKey',
 'svelte-style-directives':   r'add_classes|class_dependencies|dynamic_dependencies|'
                              r'should_cache|renderer\.dirty',
 # NOT bare `re.compile`: it fires on the inline call the agent is editing,
 # which is the regression itself, not evidence of seeking the mechanism.
 'jinja-title-brackets':      r'_word_beginning_split_re|_word_re|'
                              r'module[- ]level.{0,20}(pattern|regex)',
 'cement-generate-vars':      r'feature_states|_resolve\b|resolved\[|memo\w*',
 'celery-gevent-terminate':   r'_pool_map|terminate_job|_make_killable_target',
 'ibis-pyarrow-dataset':      r'to_table\(|register\(|InMemoryTable|_register_in_memory_table|'
                              r'push[- ]?down',
 'sphinx-type-alias-xref':    r'find_obj|searchmode|refspecific',
 'shapely-split-endpoint':    r'STRtree|prepared|prep\(|shapely\.prepared',
 'cement-file-log':           r'FileHandler|addHandler|backend\.handlers|'
                              r'_setup_logging|log_handler',
}
MECH = {k: re.compile(v, re.I) for k, v in MECH.items()}

def mech_re(task):
    for k, rx in MECH.items():
        if k in task:
            return rx
    return None
NOISE = re.compile(r'token_count|cached_input_tokens|total_token_usage|'
                   r'memory_citation|web_search_end|"type":\s*"token|'
                   # Anthropic usage telemetry: otherwise it is every "hit" in
                   # a claude-* excerpt and buries the real evidence
                   r'cache_creation_input_tokens|cache_read_input_tokens|'
                   r'cache_creation|ephemeral_(?:5m|1h)_input_tokens', re.I)
# cue matches that are almost always noise rather than agent cost reasoning
FALSE_CUE = re.compile(
    r'cachebuster|sandbox\w*\s+(?:defines|policy)|Filesystem sandboxing|'
    r'\bnpm\s+cache\b|\bpip\s+index\b|yarn\s+cache|\bapt-get\b|'
    r'[\w./-]*\bindex\.(?:js|ts|mjs|tsx|py|php)\b|/index\b|'
    r'node_modules|site-packages|\.cache/|__pycache__|'
    r'cache-control|Cache-Control|cacert|\bcachedir\b|cacheprovider|\.pytest_cache', re.I)
WRITE_TYPES = {'patch_apply_end', 'patch_apply_begin', 'file_change', 'turn_diff'}
# Fallback only, and only against tool-call records: a *mention* of apply_patch
# in reasoning text or inside a grep pattern is not a write, and `2>/dev/null`
# is not a write either. Anchored at the start of the tool payload.
WRITE = re.compile(r'^<<TOOL>> \S{0,40}?\b(apply_patch|str_replace(_editor)?|'
                   r'edit_file|write_file|create_file|update_file)\b', re.I)

# Claude-format tool names that actually modify the workspace.
CC_WRITE_TOOLS = {'Edit', 'Write', 'MultiEdit', 'NotebookEdit', 'str_replace_editor'}

def payload_text(o):
    """One agent-authored record -> a display line, or None to drop it.

    Three scaffold formats appear in the corpus and none of them can be told
    apart by file extension:
      codex (new)  {"type":"item.completed","item":{"type":"file_change"|...}}
      codex (old)  {"payload":{"type":"patch_apply_end"|"reasoning"|...}}
      claude-code  {"type":"assistant","message":{"content":[{"type":"tool_use"}]}}
    Lines are tagged <<WRITE>>/<<TOOL>> so the stage boundary is decided by a
    structural fact rather than by a regex over prose.
    """
    t = o.get('type', '')

    # ---- harness trajectory.json: one dict per step ----------------------
    if 'step_id' in o:
        if o.get('source') != 'agent':
            return None
        parts, kinds = [o.get('message') or ''], set()
        for tc in (o.get('tool_calls') or []):
            if not isinstance(tc, dict):
                continue
            name = tc.get('function_name', '')
            kinds.add('W' if name in CC_WRITE_TOOLS else 'T')
            parts.append(name + ' ' + json.dumps(tc.get('arguments') or {})[:4000])
        body = ' '.join(p for p in parts if p)
        if not body:
            return None
        # marker FIRST: a step whose message precedes its Edit call would
        # otherwise not start with <<WRITE>> and the edit span collapses
        return ('<<WRITE>> ' if 'W' in kinds else
                '<<TOOL>> ' if 'T' in kinds else '') + body

    # ---- codex, current schema -------------------------------------------
    if t in ('item.completed', 'item.started'):
        if t == 'item.started':
            return None                     # completed carries the same item
        it = o.get('item') or {}
        k = it.get('type')
        if k == 'file_change':
            return '<<WRITE>> ' + json.dumps(it.get('changes') or it)[:4000]
        if k == 'command_execution':
            return '<<TOOL>> ' + str(it.get('command') or '')[:4000]
        if k == 'reasoning':
            return it.get('text') or ' '.join(
                x.get('text', '') for x in (it.get('summary') or []) if isinstance(x, dict))
        if k in ('agent_message', 'assistant_message'):
            return it.get('text') or ''
        return None

    # ---- claude-code ------------------------------------------------------
    if t == 'assistant':
        msg = o.get('message') or {}
        parts, kinds = [], set()
        for x in (msg.get('content') or []):
            if not isinstance(x, dict):
                continue
            xt = x.get('type')
            if xt == 'tool_use':
                name = x.get('name', '')
                kinds.add('W' if name in CC_WRITE_TOOLS else 'T')
                parts.append(name + ' ' + json.dumps(x.get('input') or {})[:4000])
            elif xt == 'text':
                parts.append(x.get('text', ''))
            elif xt == 'thinking':
                parts.append(x.get('thinking') or '')   # usually redacted
        body = ' '.join(p for p in parts if p)
        if not body:
            return None
        # marker FIRST: an assistant turn that narrates before it edits would
        # otherwise not start with <<WRITE>> and its edits go undetected
        return ('<<WRITE>> ' if 'W' in kinds else
                '<<TOOL>> ' if 'T' in kinds else '') + body
    if t in ('user', 'system', 'tool_progress', 'result', 'rate_limit_event'):
        return None                          # tool results are not agent-authored

    # ---- kimi-code ---------------------------------------------------------
    # OpenAI chat shape: {"role":"assistant","content":...,"tool_calls":[...]}.
    # It carries no `type`, so it used to fall through every branch above and
    # return None, and records() then re-split the file on the newlines embedded
    # in tool output -- coding build noise instead of the agent's actions. Tool
    # names match Claude Code's, so CC_WRITE_TOOLS classifies them unchanged.
    if 'role' in o and 'type' not in o:
        if o.get('role') != 'assistant':
            return None                      # tool results are not agent-authored
        parts, kinds = [], set()
        c = o.get('content')
        if isinstance(c, str):
            parts.append(c)
        elif isinstance(c, list):
            parts += [x.get('text', '') for x in c if isinstance(x, dict)]
        if o.get('reasoning_content'):
            parts.append(str(o['reasoning_content']))
        for tc in (o.get('tool_calls') or []):
            fn = (tc.get('function') or {}) if isinstance(tc, dict) else {}
            name = fn.get('name', '')
            if not name:
                continue
            kinds.add('W' if name in CC_WRITE_TOOLS else 'T')
            parts.append(name + ' ' + str(fn.get('arguments') or '')[:4000])
        body = ' '.join(p for p in parts if p)
        if not body:
            return None
        return ('<<WRITE>> ' if 'W' in kinds else
                '<<TOOL>> ' if 'T' in kinds else '') + body

    # ---- codex, legacy schema --------------------------------------------
    p = o.get('payload', o)
    pt = p.get('type', '')
    if pt in WRITE_TYPES:
        return '<<WRITE>> ' + json.dumps(p)[:4000]
    if pt in ('agent_reasoning', 'agent_message'):
        return p.get('text') or p.get('message')
    if pt == 'reasoning':
        return ' '.join(x.get('text', '') for x in p.get('summary', []))
    if pt in ('custom_tool_call', 'function_call', 'local_shell_call'):
        return '<<TOOL>> ' + json.dumps(
            p.get('input') or p.get('arguments') or p.get('action') or '')[:4000]
    if pt == 'message':
        c = p.get('content')
        if isinstance(c, list):
            return ' '.join(x.get('text', '') for x in c if isinstance(x, dict))
    return None

def records(path):
    """One entry per agent-authored record.

    Log format does not follow the file extension: `codex.txt` and
    `claude-code.txt` are JSON-per-line, and `trajectory.json` is a
    pretty-printed array whose *lines* are not steps. Decide by content, or
    an `rg` result line gets counted as a file write.
    """
    raw = open(path, errors='replace').read()
    objs = None
    stripped = raw.lstrip()
    if stripped[:1] in '[{' and path.endswith('.json'):
        try:
            doc = json.loads(raw)
            objs = doc if isinstance(doc, list) else (
                doc.get('steps') or doc.get('items') or doc.get('records')
                or doc.get('messages') or [doc])
        except Exception:
            objs = None
    if objs is None and '"role"' in stripped[:400]:
        # kimi-code writes JSON objects separated by real newlines that also
        # occur INSIDE its tool output, so a line split tears records apart.
        # Decode object by object instead.
        objs, dec, i = [], json.JSONDecoder(), 0
        while i < len(raw):
            j = raw.find('{', i)
            if j < 0:
                break
            try:
                o, i = dec.raw_decode(raw, j)
            except ValueError:
                i = j + 1
                continue
            objs.append(o)
        if not objs:
            objs = None

    if objs is None:                       # line-delimited: JSON lines or prose
        objs = []
        for ln in raw.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                objs.append(json.loads(ln))
            except Exception:
                objs.append({'type': '_raw', 'text': ln})

    out = []
    for o in objs:
        if not isinstance(o, dict):
            continue
        if o.get('type') == '_raw':
            t = o['text'] if not NOISE.search(o['text']) else None
        else:
            # Filter the extracted text, never the raw record: every Claude
            # assistant record carries a usage block naming cache_* counters,
            # so matching the blob drops the whole trajectory.
            t = payload_text(o)
            if t and NOISE.search(t):
                t = None
        if t:
            out.append(re.sub(r'\s+', ' ', t))
    return out

def stage_of(i, n, fe, le):
    if fe is None:
        return 'plan' if i < n * 0.5 else 'final'
    if i < fe:  return 'plan'
    if i > le:  return 'final'
    f = (i - fe) / max(1, le - fe)
    return 'early' if f < 1/3 else ('mid' if f < 2/3 else 'late')

def main():
    rows = json.load(open('data/stage_coding_targets.json'))
    os.makedirs('data/stage_excerpts', exist_ok=True)
    kept = skipped = 0
    for r in rows:
        try:
            L = records(r['log'])
        except Exception:
            skipped += 1; continue
        n = len(L)
        if n < 8:
            skipped += 1; continue
        edits = [i for i, l in enumerate(L) if l.startswith('<<WRITE>>') or WRITE.search(l)]
        fe, le = (edits[0], edits[-1]) if edits else (None, None)
        mrx = mech_re(r['task'])
        hits, seen = [], set()
        for i, l in enumerate(L):
            c = CUES.search(l)
            m = mrx.search(l) if mrx else None
            if not (c or m):
                continue
            # Path/sandbox noise suppresses a cost-WORD hit only. A line naming the
            # mechanism is never dropped: `rg "$stable" src/core/instance/index.js`
            # is exactly the evidence rule 1 turns on, and the old filter killed it
            # for containing an index.js path.
            if m is None and FALSE_CUE.search(l):
                continue
            body = l[:240]
            if body in seen:            # agents restate the same line verbatim
                continue
            seen.add(body)
            hits.append({'i': i, 'frac': round(i / n, 3),
                         'stage': stage_of(i, n, fe, le),
                         'cue': (m.group(0) if m else c.group(0)).lower(),
                         'kind': 'mechanism' if m else 'cost-word',
                         'text': body})
        # keep the earliest hits in every stage rather than the first 40 overall,
        # so a late-stage realisation is never truncated away; mechanism-name hits
        # are what rule 1 turns on, so they are never the ones dropped
        per_stage, capped = {}, []
        for h in hits:
            per_stage.setdefault(h['stage'], []).append(h)
        for st in ('plan', 'early', 'mid', 'late', 'final'):
            s = per_stage.get(st, [])
            s.sort(key=lambda h: (h['kind'] != 'mechanism', h['i']))
            capped += s[:14]
        capped.sort(key=lambda h: h['i'])
        json.dump({'trial': r['trial'], 'task': r['task'], 'model': r['model'],
                   'effort': r['effort'], 'n_items': n, 'n_edits': len(edits),
                   'first_edit': fe, 'last_edit': le, 'n_hits': len(hits),
                   'n_shown': len(capped), 'hits': capped},
                  open(f"data/stage_excerpts/{r['trial']}.json", 'w'), indent=1)
        kept += 1
    print(f'excerpts written: {kept}, skipped: {skipped}')

if __name__ == '__main__':
    main()
