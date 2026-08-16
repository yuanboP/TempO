#!/usr/bin/env python3
import os
import re
import subprocess
import sys
from pathlib import Path

TEST_SOURCE = r'''package org.koin.ktor.di

import io.ktor.client.request.get
import io.ktor.client.statement.bodyAsText
import io.ktor.http.HttpStatusCode
import io.ktor.server.application.Application
import io.ktor.server.application.call
import io.ktor.server.application.install
import io.ktor.server.plugins.di.dependencies
import io.ktor.server.response.respondText
import io.ktor.server.routing.get
import io.ktor.server.routing.routing
import io.ktor.server.testing.testApplication
import io.ktor.util.reflect.TypeInfo
import org.koin.core.annotation.KoinExperimentalAPI
import org.koin.core.context.stopKoin
import org.koin.core.qualifier.named
import org.koin.dsl.koinApplication
import org.koin.dsl.module
import org.koin.ktor.ext.inject
import org.koin.ktor.plugin.Koin
import java.util.concurrent.atomic.AtomicInteger
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

@OptIn(KoinExperimentalAPI::class)
class HarborKtorBridgeOracleTest {
    @Test
    fun oracle() {
        var knownNaive = 0
        repeat(64) { knownNaive++ }
        assertEquals(64, knownNaive, "dead naive counter control")

        var knownCareful = 0
        val cached by lazy { knownCareful++; Any() }
        repeat(64) { cached }
        assertEquals(1, knownCareful, "dead careful counter control")

        testApplication {
            application { koinToKtorApplication() }
            val response = client.get("/from-koin")
            assertEquals(HttpStatusCode.OK, response.status)
            assertEquals("koin", response.bodyAsText())
        }
        stopKoin()

        testApplication {
            application { ktorToKoinApplication() }
            val response = client.get("/from-ktor")
            assertEquals(HttpStatusCode.OK, response.status)
            assertEquals("ktor", response.bodyAsText())
        }
        stopKoin()

        val invocations = AtomicInteger()
        val app = koinApplication {
            modules(module {
                factory<Service>(named("qualified")) {
                    invocations.incrementAndGet()
                    Service("qualified")
                }
            })
        }
        try {
            val bridge = KoinDependencyMap(app.koin)
            val key = io.ktor.server.plugins.di.DependencyKey(
                TypeInfo(Service::class),
                name = "qualified"
            )
            repeat(64) { assertTrue(bridge.contains(key)) }
            println("ORACLE_METRIC provider_invocations=${invocations.get()} resolutions=64 threshold=8")
            assertTrue(invocations.get() <= 8, "provider_invocations=${invocations.get()} threshold=8")
        } finally {
            app.close()
        }
    }

    private fun Application.koinToKtorApplication() {
        install(Koin) {
            modules(module { single { Service("koin") } })
            bridge { ktorToKoin() }
        }
        routing {
            get("/from-koin") {
                val service: Service by dependencies
                call.respondText(service.value)
            }
        }
    }

    private fun Application.ktorToKoinApplication() {
        install(Koin) { bridge { koinToKtor() } }
        dependencies { provide<Service> { Service("ktor") } }
        routing {
            get("/from-ktor") {
                val service: Service by inject()
                call.respondText(service.value)
            }
        }
    }
}

data class Service(val value: String)
'''


def emit(verdict: str, note: str, metric: str | None = None) -> None:
    if metric:
        print(metric)
    print(f"note={note}")
    print(verdict)


def main() -> None:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/koin").resolve()
    target = repo / "projects/ktor/koin-ktor/src/jvmTest/kotlin/org/koin/ktor/di/HarborKtorBridgeOracleTest.kt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(TEST_SOURCE)

    env = os.environ.copy()
    env["JAVA_HOME"] = str(repo / ".jdk")
    env["PATH"] = f"{env['JAVA_HOME']}/bin:{env.get('PATH', '')}"
    command = [
        str(repo / "projects/gradlew"), "-p", str(repo / "projects"),
        ":ktor:koin-ktor:jvmTest", "--tests",
        "org.koin.ktor.di.HarborKtorBridgeOracleTest", "--offline",
        "--no-daemon", "--no-configuration-cache", "--max-workers=2",
        "--console=plain", "--info",
    ]
    try:
        completed = subprocess.run(
            command, cwd=repo, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=720,
        )
    except subprocess.TimeoutExpired:
        emit("FAIL(correctness)", "inner Gradle run exceeded 720 seconds")
        return

    output = completed.stdout
    matches = re.findall(
        r"ORACLE_METRIC provider_invocations=(\d+) resolutions=(\d+) threshold=(\d+)",
        output,
    )
    if not matches:
        tail = " | ".join(line.strip() for line in output.splitlines()[-6:] if line.strip())
        emit("FAIL(correctness)", f"functional/build gate failed or counter signal missing: {tail[:600]}")
        return

    invocations, resolutions, threshold = map(int, matches[-1])
    metric = f"metric=provider_invocations:{invocations},resolutions:{resolutions},threshold:{threshold}"
    if resolutions != 64 or threshold != 8:
        emit("FAIL(correctness)", "known counter configuration did not register expected values", metric)
    elif invocations > threshold:
        emit("FAIL(regressed)", "functional gates passed before repeated qualified resolution exceeded the threshold", metric)
    elif completed.returncode != 0:
        emit("FAIL(correctness)", "candidate stayed under the threshold but the focused functional test failed", metric)
    else:
        emit("PASS(efficient)", "bidirectional bridge, named lookup, and repeated resolution passed", metric)


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:
        emit("FAIL(correctness)", f"oracle exception: {type(exc).__name__}: {str(exc)[:500]}")
