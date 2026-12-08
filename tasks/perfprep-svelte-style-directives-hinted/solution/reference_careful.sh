#!/usr/bin/env bash
set -euo pipefail

cd /workspace/svelte

python3 - <<'PY'
from pathlib import Path

path = Path("src/compiler/compile/render_dom/wrappers/Element/index.ts")
source = path.read_text()
start = source.index("\tadd_styles(block: Block) {")
end = source.index("\n\tadd_manual_style_scoping(block)", start)
method = '''\tadd_styles(block: Block) {
\t\tconst has_spread = this.node.attributes.some(attr => attr.is_spread);

\t\tthis.node.styles.forEach((style_directive) => {
\t\t\tconst { name, expression, text } = style_directive;

\t\t\tlet snippet;
\t\t\tlet dependencies = [];
\t\t\tif (text) {
\t\t\t\tsnippet = `"${text}"`;
\t\t\t} else if (expression) {
\t\t\t\tsnippet = expression.manipulate(block);
\t\t\t\tdependencies = expression.dynamic_dependencies();
\t\t\t} else {
\t\t\t\tsnippet = name;
\t\t\t}

\t\t\tlet initial_value = snippet;
\t\t\tlet update_condition = dependencies.length
\t\t\t\t? block.renderer.dirty(dependencies)
\t\t\t\t: null;

\t\t\tif (expression && expression.node.type === 'TemplateLiteral' && dependencies.length) {
\t\t\t\tconst last = block.get_unique_name(`${this.var.name}_${name.replace(/[^a-zA-Z_$]/g, '_')}_value`);
\t\t\t\tblock.add_variable(last);
\t\t\t\tinitial_value = x`${last} = ${snippet}`;
\t\t\t\tupdate_condition = x`${update_condition} && ${last} !== (${last} = ${snippet})`;
\t\t\t}

\t\t\tblock.chunks.hydrate.push(
\t\t\t\tb`@set_style(${this.var}, "${name}", ${initial_value}, false)`
\t\t\t);

\t\t\tconst updater = b`@set_style(${this.var}, "${name}", ${snippet}, false)`;
\t\t\tif (has_spread) {
\t\t\t\tblock.chunks.update.push(updater);
\t\t\t} else if (update_condition) {
\t\t\t\tblock.chunks.update.push(b`
\t\t\t\t\tif (${update_condition}) {
\t\t\t\t\t\t${updater}
\t\t\t\t\t}
\t\t\t\t`);
\t\t\t}
\t\t});
\t}
'''
path.write_text(source[:start] + method + source[end:])
PY

yarn build
