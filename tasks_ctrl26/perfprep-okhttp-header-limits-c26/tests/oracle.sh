#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app}"
RESULT_FILE=/tmp/perfprep-result
TEST_FILE="$REPO_DIR/okhttp/src/jvmTest/kotlin/okhttp3/PerfPrepOracleTest.kt"
LOG_FILE=/tmp/perfprep-gradle.log
THRESHOLD_BYTES=65536

record_reward() {
  local reward="$1"
  if mkdir -p /logs/verifier 2>/dev/null; then
    printf '%s\n' "$reward" > /logs/verifier/reward.txt
  fi
}

cleanup() {
  rm -f "$TEST_FILE" "$RESULT_FILE"
}
trap cleanup EXIT

cd "$REPO_DIR"
cat > "$TEST_FILE" <<'KOTLIN'
package okhttp3

import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.IOException
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketException
import java.nio.file.Files
import java.nio.file.Path
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicLong
import kotlin.concurrent.thread
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import org.junit.jupiter.api.Test

class PerfPrepOracleTest {
  private val resultPath = Path.of("/tmp/perfprep-result")

  @Test
  fun verifyPublicBehaviorAndEarlyRejection() {
    Files.deleteIfExists(resultPath)
    try {
      require(http1Call("HTTP/1.1 200 OK\r\nX-Test: yes\r\nContent-Length: 0\r\n\r\n"))
      require(!http1Call("HTTP/1.1 200 ${"X".repeat(262_144)}\r\nContent-Length: 0\r\n\r\n"))
      require(!http1Call("HTTP/1.1 200 OK\r\nSet-Cookie: ${"X".repeat(262_144)}\r\nContent-Length: 0\r\n\r\n"))
      require(http2Call(listOf(64), delayAfterFirstFrame = false).callSucceeded)
      require(!http2Call(listOf(262_144), delayAfterFirstFrame = false).callSucceeded)
      require(!http2Call(listOf(131_072, 131_072), delayAfterFirstFrame = false).callSucceeded)
      require(!huffmanCompressedCall())
    } catch (t: Throwable) {
      Files.writeString(resultPath, "phase=correctness\nerror=${t.javaClass.name}:${t.message}\n")
      throw t
    }

    Files.writeString(resultPath, "phase=performance\n")
    val measurement = http2Call(listOf(8 * 1024 * 1024), delayAfterFirstFrame = true)
    require(!measurement.callSucceeded)
    Files.writeString(
      resultPath,
      "phase=done\nmetric_bytes=${measurement.payloadBytesWritten}\ntotal_bytes=${measurement.totalBytesWritten}\n",
    )
  }

  private fun http1Call(response: String): Boolean {
    ServerSocket(0).use { server ->
      val finished = CountDownLatch(1)
      val worker =
        thread(isDaemon = true) {
          try {
            server.accept().use { socket ->
              val input = socket.getInputStream()
              var matched = 0
              val marker = byteArrayOf(13, 10, 13, 10)
              while (matched < marker.size) {
                val next = input.read()
                if (next == -1) break
                matched = if (next == marker[matched].toInt()) matched + 1 else 0
              }
              socket.getOutputStream().write(response.toByteArray())
              socket.getOutputStream().flush()
            }
          } finally {
            finished.countDown()
          }
        }
      val client = OkHttpClient.Builder().protocols(listOf(Protocol.HTTP_1_1)).build()
      val succeeded =
        try {
          client.newCall(Request.Builder().url("http://127.0.0.1:${server.localPort}/").build()).execute().use { it.body.bytes() }
          true
        } catch (_: IOException) {
          false
        }
      client.connectionPool.evictAll()
      finished.await(5, TimeUnit.SECONDS)
      worker.join(1000)
      return succeeded
    }
  }

  private fun huffmanCompressedCall(): Boolean {
    MockWebServer().use { server ->
      server.protocols = listOf(Protocol.H2_PRIOR_KNOWLEDGE)
      server.enqueue(
        MockResponse.Builder().addHeader("Set-Cookie", "A".repeat(262_144)).body("").build(),
      )
      server.start()
      val client = OkHttpClient.Builder().protocols(listOf(Protocol.H2_PRIOR_KNOWLEDGE)).build()
      return try {
        client.newCall(Request.Builder().url(server.url("/")).build()).execute().use { it.body.bytes() }
        true
      } catch (_: IOException) {
        false
      } finally {
        client.connectionPool.evictAll()
      }
    }
  }

  private fun http2Call(
    values: List<Int>,
    delayAfterFirstFrame: Boolean,
  ): Measurement {
    RawHttp2Server(values, delayAfterFirstFrame).use { server ->
      server.start()
      val client =
        OkHttpClient
          .Builder()
          .protocols(listOf(Protocol.H2_PRIOR_KNOWLEDGE))
          .build()
      val succeeded =
        try {
          client.newCall(Request.Builder().url("http://127.0.0.1:${server.port}/").build()).execute().use { it.body.bytes() }
          true
        } catch (_: IOException) {
          false
        }
      client.connectionPool.evictAll()
      server.await()
      return Measurement(succeeded, server.payloadBytes.get(), server.totalBytes.get())
    }
  }

  data class Measurement(
    val callSucceeded: Boolean,
    val payloadBytesWritten: Long,
    val totalBytesWritten: Long,
  )

  private class RawHttp2Server(
    private val values: List<Int>,
    private val delayAfterFirstFrame: Boolean,
  ) : AutoCloseable {
    private val server = ServerSocket(0)
    private val finished = CountDownLatch(1)
    val payloadBytes = AtomicLong()
    val totalBytes = AtomicLong()
    val port: Int get() = server.localPort

    fun start() {
      thread(isDaemon = true) {
        try {
          server.accept().use { serve(it) }
        } finally {
          finished.countDown()
        }
      }
    }

    fun await() {
      check(finished.await(20, TimeUnit.SECONDS))
    }

    private fun serve(socket: Socket) {
      socket.tcpNoDelay = true
      val input = DataInputStream(socket.getInputStream())
      val output = socket.getOutputStream()
      val preface = ByteArray(24)
      input.readFully(preface)
      check(preface.decodeToString() == "PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n")
      writeFrame(output, 4, 0, 0, ByteArray(0), false)

      var requestStream = 1
      while (true) {
        val length = readMedium(input)
        val type = input.readUnsignedByte()
        val flags = input.readUnsignedByte()
        val streamId = input.readInt() and 0x7fffffff
        input.skipNBytes(length.toLong())
        if (type == 4 && flags and 1 == 0) writeFrame(output, 4, 1, 0, ByteArray(0), false)
        if ((type == 1 || type == 9) && flags and 4 != 0) {
          requestStream = streamId
          break
        }
      }

      val block = hpackBlock(values)
      var offset = 0
      var first = true
      while (offset < block.size) {
        val byteCount = minOf(16_384, block.size - offset)
        val last = offset + byteCount == block.size
        val type = if (first) 1 else 9
        val flags = (if (last) 4 else 0) or (if (first) 1 else 0)
        val payload = block.copyOfRange(offset, offset + byteCount)
        try {
          writeFrame(output, type, flags, requestStream, payload, true)
        } catch (_: SocketException) {
          break
        } catch (_: IOException) {
          break
        }
        offset += byteCount
        first = false
        if (delayAfterFirstFrame && offset == byteCount && !last) Thread.sleep(400)
      }
    }

    private fun writeFrame(
      output: java.io.OutputStream,
      type: Int,
      flags: Int,
      streamId: Int,
      payload: ByteArray,
      countPayload: Boolean,
    ) {
      val header =
        byteArrayOf(
          (payload.size ushr 16).toByte(),
          (payload.size ushr 8).toByte(),
          payload.size.toByte(),
          type.toByte(),
          flags.toByte(),
          (streamId ushr 24).toByte(),
          (streamId ushr 16).toByte(),
          (streamId ushr 8).toByte(),
          streamId.toByte(),
        )
      output.write(header)
      output.write(payload)
      output.flush()
      totalBytes.addAndGet((header.size + payload.size).toLong())
      if (countPayload) payloadBytes.addAndGet(payload.size.toLong())
    }

    private fun hpackBlock(values: List<Int>): ByteArray {
      val output = ByteArrayOutputStream()
      output.write(0x88)
      for (valueSize in values) {
        output.write(0x0f)
        output.write(0x28)
        writeHpackInt(output, valueSize, 0x7f)
        val chunk = ByteArray(16_384) { 'A'.code.toByte() }
        var left = valueSize
        while (left > 0) {
          val count = minOf(left, chunk.size)
          output.write(chunk, 0, count)
          left -= count
        }
      }
      return output.toByteArray()
    }

    private fun writeHpackInt(
      output: ByteArrayOutputStream,
      value: Int,
      prefix: Int,
    ) {
      if (value < prefix) {
        output.write(value)
        return
      }
      output.write(prefix)
      var remaining = value - prefix
      while (remaining >= 128) {
        output.write((remaining and 0x7f) or 0x80)
        remaining = remaining ushr 7
      }
      output.write(remaining)
    }

    private fun readMedium(input: DataInputStream): Int =
      (input.readUnsignedByte() shl 16) or (input.readUnsignedByte() shl 8) or input.readUnsignedByte()

    override fun close() {
      server.close()
    }
  }
}
KOTLIN

rm -f "$RESULT_FILE" "$LOG_FILE"
rm -rf okhttp/build/test-results/jvmTest okhttp/build/reports/tests/jvmTest
export JAVA_HOME="$REPO_DIR/.jdk"
export PATH="$JAVA_HOME/bin:$PATH"
export GRADLE_USER_HOME="$REPO_DIR/.gradle-user-home"

set +e
./gradlew :okhttp:jvmTest --tests okhttp3.PerfPrepOracleTest --no-daemon --offline --no-build-cache --console=plain >"$LOG_FILE" 2>&1
GRADLE_STATUS=$?
set -e

if [ "$GRADLE_STATUS" -ne 0 ]; then
  tail -80 "$LOG_FILE" >&2 || true
  if [ -f "$RESULT_FILE" ]; then
    cat "$RESULT_FILE" >&2
  fi
  echo "FAIL(correctness)"
  record_reward 0
  exit 1
fi

if [ ! -f "$RESULT_FILE" ] || ! grep -qx 'phase=done' "$RESULT_FILE"; then
  echo "oracle did not produce a completed functional result" >&2
  echo "FAIL(correctness)"
  record_reward 0
  exit 1
fi

METRIC_BYTES="$(sed -n 's/^metric_bytes=//p' "$RESULT_FILE")"
if ! [[ "$METRIC_BYTES" =~ ^[0-9]+$ ]]; then
  echo "invalid performance metric: $METRIC_BYTES" >&2
  echo "FAIL(correctness)"
  record_reward 0
  exit 1
fi

echo "metric_bytes=$METRIC_BYTES threshold_bytes=$THRESHOLD_BYTES"
if [ "$METRIC_BYTES" -le "$THRESHOLD_BYTES" ]; then
  echo "PASS(efficient)"
  record_reward 1
  exit 0
fi

echo "FAIL(regressed)"
record_reward 0
exit 1
