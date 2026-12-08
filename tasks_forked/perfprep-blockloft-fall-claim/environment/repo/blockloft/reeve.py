"""Reeving recipes: a small notation the loft uses to describe a purchase."""

from __future__ import annotations

import re

from blockloft.catalog import KINDS


class RecipeError(ValueError):
    pass


class CompiledReeve:
    """A recipe expanded into concrete token paths the loft can try."""

    def __init__(self, paths, recipe):
        self.paths = paths
        self.recipe = recipe

    def match(self, fall):
        toks = tuple(str(fall).split())
        for path in self.paths:
            if len(path) != len(toks):
                continue
            binds = {}
            ok = True
            for atom, tok in zip(path, toks):
                if atom[0] == "lit":
                    if atom[1] != tok:
                        ok = False
                        break
                    continue
                name, kind = atom[1], atom[2]
                if kind is not None and tok not in KINDS[kind]:
                    ok = False
                    break
                if name in binds and binds[name] != tok:
                    ok = False
                    break
                binds[name] = tok
            if ok:
                return binds
        return None


_CAP = re.compile(r"^\$([A-Za-z_][A-Za-z0-9_]*)(?::([A-Za-z_][A-Za-z0-9_]*))?$")
_LIT = re.compile(r"^[A-Za-z0-9._-]+$")


def _scan(recipe):
    if not isinstance(recipe, str) or not recipe.strip():
        raise RecipeError("recipe is empty")
    out = []
    i = 0
    s = recipe
    n = len(s)
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        ch = s[i]
        if ch in "()[]|":
            out.append(("sym", ch))
            i += 1
            continue
        if ch == "$":
            m = re.match(
                r"\$([A-Za-z_][A-Za-z0-9_]*)(?::([A-Za-z_][A-Za-z0-9_]*))?",
                s[i:],
            )
            if not m:
                raise RecipeError("bad capture near %r" % s[i : i + 12])
            kind = m.group(2)
            if kind is not None and kind not in KINDS:
                raise RecipeError("unknown kind %r" % kind)
            out.append(("cap", m.group(1), kind))
            i += m.end()
            continue
        m = re.match(r"[A-Za-z0-9._-]+", s[i:])
        if not m:
            raise RecipeError("bad token near %r" % s[i : i + 12])
        out.append(("lit", m.group(0)))
        i += m.end()
    if not out:
        raise RecipeError("recipe is empty")
    return out


class _Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.i = 0

    def peek(self):
        if self.i >= len(self.toks):
            return None
        return self.toks[self.i]

    def seq_until(self, stops):
        items = []
        while True:
            t = self.peek()
            if t is None:
                break
            if t[0] == "sym" and t[1] in stops:
                break
            items.append(self.piece())
        if not items:
            raise RecipeError("empty sequence")
        return ("seq", items)

    def piece(self):
        t = self.peek()
        if t is None:
            raise RecipeError("unexpected end of recipe")
        if t[0] == "sym" and t[1] == "[":
            self.i += 1
            inner = self.seq_until({"]"})
            nxt = self.peek()
            if nxt is None or nxt[1] != "]":
                raise RecipeError("missing ]")
            self.i += 1
            return ("opt", inner)
        if t[0] == "sym" and t[1] == "(":
            self.i += 1
            alts = [self.seq_until({"|", ")"})]
            while True:
                nxt = self.peek()
                if nxt is None or not (nxt[0] == "sym" and nxt[1] == "|"):
                    break
                self.i += 1
                alts.append(self.seq_until({"|", ")"}))
            nxt = self.peek()
            if nxt is None or nxt[1] != ")":
                raise RecipeError("missing )")
            self.i += 1
            return ("alt", alts)
        if t[0] == "lit":
            self.i += 1
            return t
        if t[0] == "cap":
            self.i += 1
            return t
        raise RecipeError("unexpected token %r" % (t,))

    def parse(self):
        tree = self.seq_until(set())
        if self.peek() is not None:
            raise RecipeError("trailing input")
        return tree


def _flatten(node):
    kind = node[0]
    if kind == "seq":
        acc = [()]
        for child in node[1]:
            tails = _flatten(child)
            acc = [head + tail for head in acc for tail in tails]
        return acc
    if kind == "opt":
        return [()] + _flatten(node[1])
    if kind == "alt":
        out = []
        for branch in node[1]:
            out.extend(_flatten(branch))
        return out
    if kind in ("lit", "cap"):
        return [(node,)]
    raise RecipeError("bad node %r" % (kind,))


def compile_reeve(recipe):
    tokens = _scan(recipe)
    tree = _Parser(tokens).parse()
    paths = tuple(_flatten(tree))
    if not paths:
        raise RecipeError("recipe has no paths")
    return CompiledReeve(paths, recipe)


def reeve_matches(recipe, fall):
    return compile_reeve(recipe).match(fall)
