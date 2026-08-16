#!/bin/sh
set -eu

repo=https://github.com/prometheus-operator/prometheus-operator.git
revision=6f2ba5065851fb169dd36dabb6f0e6de8b5ab7e7

rm -rf /workspace
git init /workspace
git -C /workspace remote add origin "$repo"
git -C /workspace fetch --depth 1 origin "$revision"
git -C /workspace checkout --detach FETCH_HEAD
rm -rf /workspace/.git

cd /workspace
go mod download
GOMAXPROCS=2 go test ./pkg/prometheus -run '^$' -count=1
