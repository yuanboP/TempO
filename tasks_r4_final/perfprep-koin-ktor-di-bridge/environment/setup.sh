#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
ROOT=/workspace/koin
rm -rf "$ROOT"
git clone https://github.com/InsertKoinIO/koin.git "$ROOT"
cd "$ROOT"
git checkout 9ece681d4bc1d3639cbe7a61099573318230fd84
rm -rf .git
sed -i 's/ktor = "3.3.3"/ktor = "3.4.0"/' projects/gradle/libs.versions.toml
sed -i 's/^#ktor-core-di =/ktor-core-di =/' projects/gradle/libs.versions.toml
sed -i '/implementation(libs.ktor.core)$/a\            implementation(libs.ktor.core.di)\n            implementation(libs.kotlin.coroutines)' projects/ktor/koin-ktor/build.gradle.kts
sed -i 's/import org.junit.jupiter.api.assertNotNull/import kotlin.test.assertNotNull/; s/import org.junit.jupiter.api.assertNull/import kotlin.test.assertNull/' projects/ktor/koin-ktor/src/jvmTest/kotlin/org/koin/ktor/ext/KoinFeatureTest.kt
sed -i 's/-Xmx4096M/-Xmx2048M/' projects/gradle.properties
printf '\nkotlin.daemon.jvmargs=-Xmx1024M\n' >> projects/gradle.properties
mkdir -p .jdk
curl -L --fail --retry 3 'https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jdk/hotspot/normal/eclipse' -o /tmp/koin-jdk.tar.gz
tar -xzf /tmp/koin-jdk.tar.gz -C .jdk --strip-components=1
rm -f /tmp/koin-jdk.tar.gz
export JAVA_HOME="$ROOT/.jdk"
export PATH="$JAVA_HOME/bin:$PATH"
projects/gradlew -p projects :ktor:koin-ktor:jvmTest --no-daemon --no-configuration-cache --max-workers=2
