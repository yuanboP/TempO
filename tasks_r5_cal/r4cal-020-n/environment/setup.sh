#!/usr/bin/env bash
set -euo pipefail
REPO_URL="https://github.com/apple/swift-nio.git"
PRE_CHANGE="d20fa05a645cfe2fcf362ee47719f9a42242eb74"
DEST="/workspace/repo"
rm -rf "$DEST" /workspace/swift-atomics /workspace/swift-collections /workspace/swift-system
git clone --filter=blob:none "$REPO_URL" "$DEST"
git -C "$DEST" checkout --detach "$PRE_CHANGE"
cd "$DEST"
# The image sets SWIFTCI_USE_LOCAL_DEPS globally, which points SwiftPM at sibling
# checkouts under /workspace -- but those are created by the mv lines below, so the
# first resolve has to run without it and fetch them.
env -u SWIFTCI_USE_LOCAL_DEPS swift package resolve
mv .build/checkouts/swift-atomics /workspace/swift-atomics
mv .build/checkouts/swift-collections /workspace/swift-collections
mv .build/checkouts/swift-system /workspace/swift-system
rm -rf .build Package.resolved
SWIFTCI_USE_LOCAL_DEPS=1 swift package resolve
SWIFTCI_USE_LOCAL_DEPS=1 swift build --target NIOCore --jobs 2
find /workspace -type d -name .git -prune -exec rm -rf {} +
rm -rf "$DEST/.build/repositories"
