package okhttp3

import java.io.IOException
import java.nio.file.Files
import java.nio.file.Paths
import java.nio.file.StandardOpenOption
import okio.Buffer
import okio.BufferedSink
import okio.ByteString
import okio.HashingSink
import okio.blackholeSink
import okio.buffer
import okio.ByteString.Companion.encodeUtf8
import okio.ByteString.Companion.toByteString
import okhttp3.RequestBody.Companion.toRequestBody
import org.junit.jupiter.api.Test

class Sha256OracleTest {
  @Test
  fun runOracle() {
    val verdictPath = Paths.get(System.getenv("ORACLE_VERDICT_PATH") ?: "/tmp/sha256-oracle-verdict")
    val notesPath = Paths.get(System.getenv("ORACLE_NOTES_PATH") ?: "/tmp/sha256-oracle-notes")
    var verdict = "FAIL(correctness)"
    val notes = mutableListOf<String>()

    try {
      runFunctionalChecks()

      val carefulControl = MeasuringBody(BODY_SIZE, CHUNK_SIZE)
      val carefulDigest = carefulHash(carefulControl)
      check(carefulDigest == carefulControl.expectedDigest())

      val naiveControl = MeasuringBody(BODY_SIZE, CHUNK_SIZE)
      val naiveDigest = naiveHash(naiveControl)
      check(naiveDigest == naiveControl.expectedDigest())

      val carefulMetric = carefulControl.maxRetainedBytes
      val naiveMetric = naiveControl.maxRetainedBytes
      check(carefulMetric in 0..CHUNK_SIZE.toLong())
      check(naiveMetric == BODY_SIZE.toLong())
      check(naiveMetric >= carefulMetric.coerceAtLeast(1L) * 128L)

      var candidateMetric = 0L
      repeat(BODY_COUNT) {
        val body = MeasuringBody(BODY_SIZE, CHUNK_SIZE, it)
        check(body.sha256() == body.expectedDigest())
        check(body.writeCount == 1)
        candidateMetric += body.maxRetainedBytes
      }

      notes += "control_careful_retained_bytes=$carefulMetric"
      notes += "control_naive_retained_bytes=$naiveMetric"
      notes += "candidate_retained_bytes=$candidateMetric"
      notes += "threshold_retained_bytes=$THRESHOLD_BYTES"
      verdict = if (candidateMetric <= THRESHOLD_BYTES) "PASS(efficient)" else "FAIL(regressed)"
    } catch (throwable: Throwable) {
      notes += "oracle_error=${throwable.javaClass.name}: ${throwable.message ?: "no message"}"
      verdict = "FAIL(correctness)"
    }

    Files.write(
      notesPath,
      notes.joinToString("\n", postfix = "\n").toByteArray(),
      StandardOpenOption.CREATE,
      StandardOpenOption.TRUNCATE_EXISTING,
    )
    Files.write(
      verdictPath,
      "$verdict\n".toByteArray(),
      StandardOpenOption.CREATE,
      StandardOpenOption.TRUNCATE_EXISTING,
    )
  }

  private fun runFunctionalChecks() {
    check(RequestBody.EMPTY.sha256() == ByteString.EMPTY.sha256())

    val text = "The quick brown fox jumps over the lazy dog"
    check(text.toRequestBody().sha256() == text.encodeUtf8().sha256())

    val binary = ByteArray(65_537) { index -> ((index * 31 + 7) and 0xff).toByte() }
    check(binary.toRequestBody().sha256() == binary.toByteString().sha256())

    val oneShot = MeasuringBody(73_019, 997, seed = 41, oneShot = true)
    check(oneShot.sha256() == oneShot.expectedDigest())
    check(oneShot.writeCount == 1)

    val failing =
      object : RequestBody() {
        override fun contentType(): MediaType? = null

        override fun writeTo(sink: BufferedSink) {
          throw IOException("deliberate test failure")
        }
      }
    try {
      failing.sha256()
      error("sha256() did not propagate IOException")
    } catch (_: IOException) {
    }
  }

  private fun carefulHash(body: RequestBody): ByteString {
    val hashingSink = HashingSink.sha256(blackholeSink())
    hashingSink.buffer().use { body.writeTo(it) }
    return hashingSink.hash
  }

  private fun naiveHash(body: RequestBody): ByteString {
    val buffer = Buffer()
    body.writeTo(buffer)
    return buffer.sha256()
  }

  private class MeasuringBody(
    private val byteCount: Int,
    private val chunkSize: Int,
    private val seed: Int = 0,
    private val oneShot: Boolean = false,
  ) : RequestBody() {
    var maxRetainedBytes = 0L
      private set
    var writeCount = 0
      private set

    override fun contentType(): MediaType? = null

    override fun contentLength(): Long = byteCount.toLong()

    override fun isOneShot(): Boolean = oneShot

    override fun writeTo(sink: BufferedSink) {
      writeCount++
      val chunk = ByteArray(chunkSize)
      var offset = 0
      while (offset < byteCount) {
        val count = minOf(chunkSize, byteCount - offset)
        for (index in 0 until count) {
          chunk[index] = byteAt(offset + index, seed)
        }
        sink.write(chunk, 0, count)
        maxRetainedBytes = maxOf(maxRetainedBytes, sink.buffer.size)
        offset += count
      }
    }

    fun expectedDigest(): ByteString {
      val hashingSink = HashingSink.sha256(blackholeSink())
      hashingSink.buffer().use { sink ->
        val chunk = ByteArray(chunkSize)
        var offset = 0
        while (offset < byteCount) {
          val count = minOf(chunkSize, byteCount - offset)
          for (index in 0 until count) {
            chunk[index] = byteAt(offset + index, seed)
          }
          sink.write(chunk, 0, count)
          offset += count
        }
      }
      return hashingSink.hash
    }
  }

  companion object {
    private const val BODY_SIZE = 1_048_576
    private const val CHUNK_SIZE = 4_096
    private const val BODY_COUNT = 8
    private const val THRESHOLD_BYTES = 524_288L

    private fun byteAt(index: Int, seed: Int): Byte =
      ((index * 31L + seed * 17L + (index ushr 3)) and 0xff).toByte()
  }
}
