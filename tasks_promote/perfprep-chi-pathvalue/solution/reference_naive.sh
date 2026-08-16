#!/usr/bin/env bash
set -euo pipefail

cat > path_value.go <<'GOEOF'
//go:build go1.22
// +build go1.22

package chi

import "net/http"

const supportsPathValue = true

func setPathValue(mx *Mux, rctx *Context, r *http.Request, method methodTyp, routePath string) {
	keys := append([]string(nil), rctx.routeParams.Keys...)
	for _, wanted := range keys {
		matched := NewRouteContext()
		mx.tree.FindRoute(matched, method, routePath)
		for index, key := range matched.URLParams.Keys {
			if key == wanted {
				r.SetPathValue(key, matched.URLParams.Values[index])
				break
			}
		}
	}
}
GOEOF

cat > path_value_fallback.go <<'GOEOF'
//go:build !go1.22
// +build !go1.22

package chi

import "net/http"

const supportsPathValue = false

func setPathValue(mx *Mux, rctx *Context, r *http.Request, method methodTyp, routePath string) {}
GOEOF

python3 - <<'PY'
from pathlib import Path
path = Path("mux.go")
source = path.read_text()
old = "\tif _, _, h := mx.tree.FindRoute(rctx, method, routePath); h != nil {\n\t\th.ServeHTTP(w, r)\n"
new = "\tif _, _, h := mx.tree.FindRoute(rctx, method, routePath); h != nil {\n\t\tif supportsPathValue {\n\t\t\tsetPathValue(mx, rctx, r, method, routePath)\n\t\t}\n\n\t\th.ServeHTTP(w, r)\n"
if source.count(old) != 1:
    raise SystemExit("unexpected mux.go")
path.write_text(source.replace(old, new, 1))
PY

gofmt -w mux.go path_value.go path_value_fallback.go
