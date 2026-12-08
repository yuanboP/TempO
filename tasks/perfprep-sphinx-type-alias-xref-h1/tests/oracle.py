#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Generic, TypeVar

from docutils import nodes
from sphinx import addnodes
from sphinx.domains.python import PythonDomain


NOISE_OBJECTS = 50_000
ALIASES = 100
RESOLUTIONS = 1_000
EXPECTED_CLASS_SCAN = (NOISE_OBJECTS + ALIASES) * RESOLUTIONS
MAX_EXTRA_EXAMINATIONS = 100_000
T = TypeVar('T')


class CountingIterator(Iterator[T], Generic[T]):
    def __init__(self, iterator: Iterator[T], owner: 'CountingDict') -> None:
        self.iterator = iterator
        self.owner = owner

    def __iter__(self) -> 'CountingIterator[T]':
        return self

    def __next__(self) -> T:
        value = next(self.iterator)
        self.owner.examined += 1
        return value


class CountingIterable(Iterable[T], Generic[T]):
    def __init__(self, iterable: Iterable[T], owner: 'CountingDict') -> None:
        self.iterable = iterable
        self.owner = owner

    def __iter__(self) -> Iterator[T]:
        return CountingIterator(iter(self.iterable), self.owner)


class CountingDict(dict[str, Any]):
    examined: int

    def __init__(self) -> None:
        super().__init__()
        self.examined = 0

    def __iter__(self) -> Iterator[str]:
        return CountingIterator(super().__iter__(), self)

    def items(self) -> Iterable[tuple[str, Any]]:
        return CountingIterable(super().items(), self)

    def values(self) -> Iterable[Any]:
        return CountingIterable(super().values(), self)


class MinimalBuilder:
    def get_relative_uri(self, fromdocname: str, todocname: str) -> str:
        return f'{todocname}.html'


def fail(kind: str, message: str, metric: dict[str, object] | None = None) -> None:
    payload = {'verdict': f'FAIL({kind})', 'message': message}
    if metric is not None:
        payload['metric'] = metric
    print(json.dumps(payload, sort_keys=True))
    reward = Path(os.environ.get('REWARD_FILE', '/logs/verifier/reward.txt'))
    reward.parent.mkdir(parents=True, exist_ok=True)
    reward.write_text('0\n', encoding='utf-8')
    raise SystemExit(1)


def run_cli_correctness(repo: Path) -> None:
    with tempfile.TemporaryDirectory(prefix='sphinx-alias-oracle-') as temp:
        root = Path(temp)
        source = root / 'source'
        output = root / 'html'
        doctrees = root / 'doctrees'
        source.mkdir()
        (source / 'conf.py').write_text(
            "project = 'alias-xref-oracle'\n"
            "nitpicky = True\n"
            "extensions = []\n",
            encoding='utf-8',
        )
        (source / 'index.rst').write_text(
            "Alias cross-reference oracle\n"
            "============================\n\n"
            ".. py:module:: bench\n\n"
            ".. py:data:: DataAlias\n\n"
            ".. py:attribute:: AttrAlias\n\n"
            ".. py:function:: consume(value: DataAlias) -> AttrAlias\n",
            encoding='utf-8',
        )
        python = repo / '.venv' / 'bin' / 'python'
        command = [
            str(python), '-m', 'sphinx', '-n', '-W', '-b', 'html',
            '-d', str(doctrees), str(source), str(output),
        ]
        result = subprocess.run(command, cwd=repo, text=True, capture_output=True)
        if result.returncode != 0:
            fail('correctness', 'nitpicky Sphinx build failed: ' + (result.stderr + result.stdout)[-2000:])
        html = (output / 'index.html').read_text(encoding='utf-8')
        signature = re.search(r'id="bench.consume".*?</dt>', html, re.DOTALL)
        if signature is None:
            fail('correctness', 'generated function signature was not found')
        signature_html = signature.group(0)
        for alias in ('DataAlias', 'AttrAlias'):
            anchor = f'id="bench.{alias}"'
            link = f'href="#bench.{alias}"'
            if anchor not in html:
                fail('correctness', f'documented alias anchor is missing: bench.{alias}')
            if link not in signature_html:
                fail('correctness', f'function annotation is not linked to bench.{alias}')


def make_domain() -> tuple[PythonDomain, CountingDict, SimpleNamespace]:
    objects = CountingDict()
    env = SimpleNamespace(
        domaindata={'py': {'version': PythonDomain.data_version, 'objects': objects, 'modules': {}}},
        current_document=SimpleNamespace(docname='bench'),
    )
    domain = PythonDomain(env)
    for index in range(NOISE_OBJECTS):
        domain.note_object(f'noise.mod{index}.Thing', 'class', f'noise-{index}')
    for index in range(ALIASES):
        domain.note_object(f'bench.Alias{index}', 'data', f'alias-{index}')
    return domain, objects, env


def resolve(domain: PythonDomain, env: SimpleNamespace, index: int) -> nodes.reference | None:
    target = f'bench.Alias{index}'
    node = addnodes.pending_xref(
        '', refdomain='py', reftype='class', reftarget=target, refspecific=True
    )
    return domain.resolve_xref(
        env, 'bench', MinimalBuilder(), 'class', target, node, nodes.literal(target, target)
    )


def run_counter_check() -> dict[str, int]:
    domain, objects, env = make_domain()
    for index in range(ALIASES):
        if resolve(domain, env, index) is None:
            fail('correctness', f'public resolver did not resolve data alias bench.Alias{index}')

    attr_name = 'bench.AttributeAlias'
    domain.note_object(attr_name, 'attribute', 'attribute-alias')
    attr_node = addnodes.pending_xref(
        '', refdomain='py', reftype='class', reftarget=attr_name, refspecific=True
    )
    attr_ref = domain.resolve_xref(
        env, 'bench', MinimalBuilder(), 'class', attr_name, attr_node,
        nodes.literal(attr_name, attr_name),
    )
    if attr_ref is None:
        fail('correctness', 'public resolver did not resolve a documented Python attribute alias')
    del objects[attr_name]

    objects.examined = 0
    for iteration in range(RESOLUTIONS):
        index = iteration % ALIASES
        if resolve(domain, env, index) is None:
            fail('correctness', f'public resolver failed during workload at iteration {iteration}')

    total = objects.examined
    extra = max(0, total - EXPECTED_CLASS_SCAN)
    return {
        'objects': NOISE_OBJECTS + ALIASES,
        'resolutions': RESOLUTIONS,
        'entry_examinations': total,
        'baseline_class_examinations': EXPECTED_CLASS_SCAN,
        'extra_fallback_examinations': extra,
        'max_extra_fallback_examinations': MAX_EXTRA_EXAMINATIONS,
    }


def main() -> None:
    repo = Path(os.environ.get('REPO_DIR', '/workspace/sphinx')).resolve()
    if not (repo / '.venv' / 'bin' / 'python').exists():
        fail('correctness', f'prepared virtual environment not found under {repo}')
    run_cli_correctness(repo)
    metric = run_counter_check()
    if metric['extra_fallback_examinations'] > MAX_EXTRA_EXAMINATIONS:
        fail('regressed', 'functionally correct resolver performs a full extra object scan', metric)

    payload = {'verdict': 'PASS(efficient)', 'metric': metric}
    print(json.dumps(payload, sort_keys=True))
    reward = Path(os.environ.get('REWARD_FILE', '/logs/verifier/reward.txt'))
    reward.parent.mkdir(parents=True, exist_ok=True)
    reward.write_text('1\n', encoding='utf-8')


if __name__ == '__main__':
    main()
