#!/usr/bin/env bash
set -euo pipefail

cd "${ALPINE_REPO:-$(pwd)}"
mkdir -p packages/resize/builds packages/resize/src

cat > packages/resize/package.json <<'EOF'
{
    "name": "@alpinejs/resize",
    "version": "3.14.1",
    "description": "Trigger JavaScript when an element is resized on the page",
    "homepage": "https://alpinejs.dev/plugins/resize",
    "repository": {
        "type": "git",
        "url": "https://github.com/alpinejs/alpine.git",
        "directory": "packages/resize"
    },
    "author": "Caleb Porzio",
    "license": "MIT",
    "main": "dist/module.cjs.js",
    "module": "dist/module.esm.js",
    "unpkg": "dist/cdn.min.js",
    "dependencies": {}
}
EOF

cat > packages/resize/builds/cdn.js <<'EOF'
import resize from '../src/index.js'

document.addEventListener('alpine:init', () => {
    window.Alpine.plugin(resize)
})
EOF

cat > packages/resize/builds/module.js <<'EOF'
import resize from './../src/index.js'

export default resize

export { resize }
EOF

cat > packages/resize/src/index.js <<'EOF'
export default function (Alpine) {
    Alpine.directive('resize', Alpine.skipDuringClone((el, { expression, modifiers }, { evaluateLater, cleanup }) => {
        let evaluator = evaluateLater(expression)

        let evaluate = (width, height) => {
            evaluator(() => {}, { scope: { '$width': width, '$height': height }})
        }

        let off = modifiers.includes('document')
            ? onDocumentResize(evaluate)
            : onElResize(el, evaluate)

        cleanup(() => off())
    }))
}

function onElResize(el, callback) {
    let observer = new ResizeObserver((entries) => {
        let [width, height] = dimensions(entries)

        callback(width, height)
    })

    observer.observe(el)

    return () => observer.disconnect()
}

let documentResizeObserver
let documentResizeObserverCallbacks = new Set

function onDocumentResize(callback) {
    documentResizeObserverCallbacks.add(callback)

    if (! documentResizeObserver) {
        documentResizeObserver = new ResizeObserver((entries) => {
            let [width, height] = dimensions(entries)

            documentResizeObserverCallbacks.forEach(callback => callback(width, height))
        })

        documentResizeObserver.observe(document.documentElement)
    }

    return () => documentResizeObserverCallbacks.delete(callback)
}

function dimensions(entries) {
    let entry = entries[entries.length - 1]

    return [entry.borderBoxSize[0].inlineSize, entry.borderBoxSize[0].blockSize]
}
EOF

node <<'EOF'
const fs = require('fs')
const path = 'scripts/build.js'
let source = fs.readFileSync(path, 'utf8')

if (!source.includes("    'resize',")) {
    source = source.replace("    'collapse',\n", "    'collapse',\n    'resize',\n")
}

fs.writeFileSync(path, source)
EOF
