#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY="apollographql/apollo-ios"
readonly PARENT_REVISION="631f23768dcf4330a45b01ba2e2c2a455e8ea126"
readonly REPO_DIR="${REPO_DIR:-/workspace/repo}"

rm -rf "$REPO_DIR"
git init -q "$REPO_DIR"
git -C "$REPO_DIR" remote add origin "https://github.com/${REPOSITORY}.git"
git -C "$REPO_DIR" fetch -q --depth 1 origin "$PARENT_REVISION"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD

cat > "$REPO_DIR/Package.swift" <<'PACKAGE'
// swift-tools-version:5.9
import PackageDescription

let package = Package(
  name: "Apollo",
  products: [
    .library(name: "Apollo", targets: ["Apollo"]),
    .library(name: "ApolloAPI", targets: ["ApolloAPI"]),
  ],
  targets: [
    .target(
      name: "Apollo",
      dependencies: ["ApolloAPI"],
      resources: [.copy("Resources/PrivacyInfo.xcprivacy")]
    ),
    .target(
      name: "ApolloAPI",
      dependencies: [],
      resources: [.copy("Resources/PrivacyInfo.xcprivacy")]
    ),
  ]
)
PACKAGE

cat > "$REPO_DIR/Sources/Apollo/FoundationNetworking+Linux.swift" <<'SWIFT'
#if canImport(FoundationNetworking)
@_exported import FoundationNetworking
#endif
#if canImport(CoreFoundation)
@_exported import CoreFoundation
#endif
SWIFT

sed -i \
  -e 's/String(kCFBundleIdentifierKey)/"CFBundleIdentifier"/' \
  -e 's/String(kCFBundleVersionKey)/"CFBundleVersion"/' \
  "$REPO_DIR/Sources/Apollo/Bundle+Helpers.swift"

git -C "$REPO_DIR" remote remove origin
rm -rf "$REPO_DIR/.git"

swift build --package-path "$REPO_DIR" --target Apollo -j 2
