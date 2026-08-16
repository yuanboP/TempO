#!/usr/bin/env bash
set -euo pipefail

readonly BOOTSTRAP_DIR=/tmp/jackson-bootstrap
readonly APP_DIR=/app/jackson-databind

checkout_repo() {
    local repository="$1"
    local commit="$2"
    local destination="$3"

    mkdir -p "$destination"
    git -C "$destination" init -q
    git -C "$destination" remote add origin "https://github.com/FasterXML/${repository}.git"
    git -C "$destination" fetch -q --depth=1 origin "$commit"
    git -C "$destination" -c advice.detachedHead=false checkout -q --detach FETCH_HEAD
}

rm -rf "$BOOTSTRAP_DIR" /app
mkdir -p "$BOOTSTRAP_DIR" /app

checkout_repo jackson-parent 5cfe02b2463711e1e677e4a38c9e423b809e71b3 "$BOOTSTRAP_DIR/jackson-parent"
checkout_repo jackson-bom 79bc4edc6d7650da63ff3cd27ec1de130cf5c1f7 "$BOOTSTRAP_DIR/jackson-bom"
checkout_repo jackson-annotations fe0ed5f976838a862d40e15a7aa1b9034902ca42 "$BOOTSTRAP_DIR/jackson-annotations"
checkout_repo jackson-core 588cc7672605ab15bff1479de41d556b0add6488 "$BOOTSTRAP_DIR/jackson-core"
checkout_repo jackson-databind 1c1c1b82f6fe6caa90f70accb2a899f053724ede "$APP_DIR"

common_args=(-B -Dcheckstyle.skip=true -Denforcer.skip=true -Djacoco.skip=true)
mvn "${common_args[@]}" -Dmaven.test.skip=true -f "$BOOTSTRAP_DIR/jackson-parent/pom.xml" install -N
mvn "${common_args[@]}" -Dmaven.test.skip=true -f "$BOOTSTRAP_DIR/jackson-bom/pom.xml" install -N
mvn "${common_args[@]}" -Dmaven.test.skip=true -f "$BOOTSTRAP_DIR/jackson-bom/base/pom.xml" install -N
mvn "${common_args[@]}" -Dmaven.test.skip=true -f "$BOOTSTRAP_DIR/jackson-annotations/pom.xml" install
mvn "${common_args[@]}" -Dmaven.test.skip=true -f "$BOOTSTRAP_DIR/jackson-core/pom.xml" install
mvn "${common_args[@]}" -DskipTests -f "$APP_DIR/pom.xml" package

rm -rf "$BOOTSTRAP_DIR" "$APP_DIR/.git"
find /root/.m2/repository -name '*.lastUpdated' -delete
