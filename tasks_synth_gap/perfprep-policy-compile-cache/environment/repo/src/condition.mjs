// Parsing and evaluation of rule conditions.

import { PolicyError } from "./errors.mjs";

function tokenize(source) {
  const tokens = [];
  let i = 0;
  while (i < source.length) {
    const ch = source[i];
    if (ch === " " || ch === "\t") {
      i += 1;
      continue;
    }
    if (ch === "(" || ch === ")") {
      tokens.push({ kind: ch });
      i += 1;
      continue;
    }
    const pair = source.slice(i, i + 2);
    if (pair === "&&" || pair === "||" || pair === "==" || pair === "!=") {
      tokens.push({ kind: pair });
      i += 2;
      continue;
    }
    if (ch === "!") {
      tokens.push({ kind: "!" });
      i += 1;
      continue;
    }
    if (ch === "'") {
      const end = source.indexOf("'", i + 1);
      if (end === -1) {
        throw new PolicyError(`unterminated string in condition: ${source}`);
      }
      tokens.push({ kind: "string", value: source.slice(i + 1, end) });
      i = end + 1;
      continue;
    }
    if (/[0-9]/.test(ch) || (ch === "-" && /[0-9]/.test(source[i + 1] ?? ""))) {
      let j = i + 1;
      while (j < source.length && /[0-9.]/.test(source[j])) {
        j += 1;
      }
      tokens.push({ kind: "number", value: Number(source.slice(i, j)) });
      i = j;
      continue;
    }
    if (/[A-Za-z_]/.test(ch)) {
      let j = i + 1;
      while (j < source.length && /[\w.]/.test(source[j])) {
        j += 1;
      }
      const word = source.slice(i, j);
      if (word === "true" || word === "false") {
        tokens.push({ kind: "boolean", value: word === "true" });
      } else {
        tokens.push({ kind: "path", value: word.split(".") });
      }
      i = j;
      continue;
    }
    throw new PolicyError(`unexpected character "${ch}" in condition: ${source}`);
  }
  return tokens;
}

const LITERALS = new Set(["string", "number", "boolean"]);

function parse(tokens, source) {
  let pos = 0;

  function parseOr() {
    let node = parseAnd();
    while (tokens[pos] !== undefined && tokens[pos].kind === "||") {
      pos += 1;
      node = { kind: "or", left: node, right: parseAnd() };
    }
    return node;
  }

  function parseAnd() {
    let node = parseUnary();
    while (tokens[pos] !== undefined && tokens[pos].kind === "&&") {
      pos += 1;
      node = { kind: "and", left: node, right: parseUnary() };
    }
    return node;
  }

  function parseUnary() {
    if (tokens[pos] !== undefined && tokens[pos].kind === "!") {
      pos += 1;
      return { kind: "not", operand: parseUnary() };
    }
    return parsePrimary();
  }

  function parsePrimary() {
    const token = tokens[pos];
    if (token === undefined) {
      throw new PolicyError(`unexpected end of condition: ${source}`);
    }
    if (token.kind === "(") {
      pos += 1;
      const node = parseOr();
      if (tokens[pos] === undefined || tokens[pos].kind !== ")") {
        throw new PolicyError(`missing ")" in condition: ${source}`);
      }
      pos += 1;
      return node;
    }
    if (token.kind !== "path") {
      throw new PolicyError(`expected an attribute path in condition: ${source}`);
    }
    pos += 1;
    const op = tokens[pos];
    if (op === undefined || (op.kind !== "==" && op.kind !== "!=")) {
      throw new PolicyError(`expected a comparison operator in condition: ${source}`);
    }
    pos += 1;
    const literal = tokens[pos];
    if (literal === undefined || !LITERALS.has(literal.kind)) {
      throw new PolicyError(`expected a literal value in condition: ${source}`);
    }
    pos += 1;
    return { kind: "cmp", op: op.kind, path: token.value, value: literal.value };
  }

  const node = parseOr();
  if (pos < tokens.length) {
    throw new PolicyError(`unexpected trailing input in condition: ${source}`);
  }
  return node;
}

export function parseCondition(source) {
  if (typeof source !== "string" || source.trim() === "") {
    throw new PolicyError("condition must be a non-empty string");
  }
  return parse(tokenize(source), source);
}

export function evaluateCondition(node, request) {
  switch (node.kind) {
    case "or":
      return evaluateCondition(node.left, request) || evaluateCondition(node.right, request);
    case "and":
      return evaluateCondition(node.left, request) && evaluateCondition(node.right, request);
    case "not":
      return !evaluateCondition(node.operand, request);
    case "cmp": {
      const actual = node.path.reduce(
        (value, key) => (value === null || value === undefined ? undefined : value[key]),
        request,
      );
      return node.op === "==" ? actual === node.value : actual !== node.value;
    }
    default:
      throw new PolicyError(`unknown condition node: ${node.kind}`);
  }
}
