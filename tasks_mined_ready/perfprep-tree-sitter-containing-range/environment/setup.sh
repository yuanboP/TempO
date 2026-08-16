#!/bin/sh
set -eu

TREE_SITTER_COMMIT=7d3feeae9a7e1d543a94747b3de8f07ee1128daa
JSON_COMMIT=001c28d7a29832b06b0e831ec77845553c89b56d

git clone https://github.com/tree-sitter/tree-sitter.git /workspace/tree-sitter
git -C /workspace/tree-sitter checkout "$TREE_SITTER_COMMIT"
git clone https://github.com/tree-sitter/tree-sitter-json.git /opt/tree-sitter-json
git -C /opt/tree-sitter-json checkout "$JSON_COMMIT"

make -C /workspace/tree-sitter libtree-sitter.a
rm -rf /workspace/tree-sitter/.git /opt/tree-sitter-json/.git
