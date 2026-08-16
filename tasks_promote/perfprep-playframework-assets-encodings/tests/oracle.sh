#!/usr/bin/env bash
set -Eeuo pipefail

metric_report="compressed_sibling_probes=unavailable"
verdict_report="FAIL(verifier-error)"
detail_report="Oracle exited unexpectedly."
finalized=0
test_file=""
backup=""
log=""

cleanup() {
  if [[ -n "$log" ]]; then
    rm -f "$log" 2>/dev/null || true
  fi
  if [[ -n "$test_file" ]]; then
    if [[ -n "$backup" ]]; then
      cp "$backup" "$test_file" 2>/dev/null || true
      rm -f "$backup" 2>/dev/null || true
    else
      rm -f "$test_file" 2>/dev/null || true
    fi
  fi
}

on_error() {
  local status=$?
  detail_report="Oracle command failed with status $status: $BASH_COMMAND"
}

on_exit() {
  local status=$?
  trap - ERR EXIT
  set +e
  cleanup
  echo "METRIC $metric_report"
  echo "VERDICT $verdict_report"
  if [[ -n "$detail_report" ]]; then
    echo "$detail_report"
  fi
  if [[ $finalized -eq 1 ]]; then
    exit "$status"
  fi
  exit 1
}

finish() {
  metric_report="$1"
  verdict_report="$2"
  detail_report="$3"
  finalized=1
  exit "$4"
}

trap on_error ERR
trap on_exit EXIT

repo="${PLAY_REPO:-$PWD}"
if [[ -d "$repo/framework" ]]; then
  framework="$repo/framework"
elif [[ -f "$repo/build.sbt" && -d "$repo/src/play" ]]; then
  framework="$repo"
else
  finish "compressed_sibling_probes=unavailable" "FAIL(correctness)" \
    "Could not locate the Play Framework checkout." 1
fi

test_file="$framework/src/play/src/test/scala/play/api/controllers/PerfPrepOracleSpec.scala"
if [[ -e "$test_file" ]]; then
  backup="$(mktemp)"
  cp "$test_file" "$backup"
fi
mkdir -p "$(dirname "$test_file")"
cat >"$test_file" <<'SCALA_ORACLE'
package controllers

import java.nio.charset.StandardCharsets
import java.nio.file.{ Files, Path }
import java.util.concurrent.atomic.AtomicInteger

import akka.actor.ActorSystem
import akka.stream.ActorMaterializer
import com.typesafe.config.ConfigFactory
import org.specs2.mutable.Specification
import play.api.{ Configuration, Mode }
import play.api.http.{ DefaultFileMimeTypesProvider, DefaultHttpErrorHandler, FileMimeTypesConfiguration, HeaderNames, Status }
import play.core.test.FakeRequest

import scala.concurrent.Await
import scala.concurrent.duration._

class PerfPrepOracleSpec extends Specification with HeaderNames with Status {
  sequential

  private val compressedSuffixes = Seq(".br", ".bz2", ".xz", ".gz")

  private def assetsConfiguration = {
    val overrides = Configuration(ConfigFactory.parseString(
      """
        |play.assets.encodings = [
        |  { accept: "br", extension: "br" },
        |  { accept: "bz2", extension: "bz2" },
        |  { accept: "xz", extension: "xz" },
        |  { accept: "gzip", extension: "gz" }
        |]
      """.stripMargin))
    AssetsConfiguration.fromConfiguration(Configuration.reference ++ overrides, Mode.Prod)
  }

  private def writeAssets(contents: Map[String, String]): Path = {
    val root = Files.createTempDirectory("perfprep-assets")
    contents.foreach { case (name, content) =>
      Files.write(root.resolve(name), content.getBytes(StandardCharsets.UTF_8))
    }
    root
  }

  private def countingResource(root: Path, compressedLookups: AtomicInteger): String => Option[java.net.URL] = {
    val resource: String => Option[java.net.URL] = { name =>
      if (compressedSuffixes.exists(name.endsWith) && !sys.env.contains("PERFPREP_BREAK_INSTRUMENT")) {
        compressedLookups.incrementAndGet()
      }
      val path = root.resolve(name.stripPrefix("/public/"))
      if (Files.isRegularFile(path)) Some(path.toUri.toURL) else None
    }
    resource
  }

  private def newAssets(root: Path, compressedLookups: AtomicInteger) = {
    val resource = countingResource(root, compressedLookups)
    val mimeTypes = new DefaultFileMimeTypesProvider(FileMimeTypesConfiguration()).get
    val metadata = new DefaultAssetsMetadata(assetsConfiguration, resource, mimeTypes)
    new AssetsBuilder(DefaultHttpErrorHandler, metadata)
  }

  private def fetch(assets: AssetsBuilder, acceptEncoding: Option[String])(
      implicit materializer: ActorMaterializer): (play.api.mvc.Result, String) = {
    val request = acceptEncoding.fold(FakeRequest("GET", "/asset.txt")) { value =>
      FakeRequest("GET", "/asset.txt").withHeaders(ACCEPT_ENCODING -> value)
    }
    val result = Await.result(assets.at("/public", "asset.txt").apply(request), 30.seconds)
    val body = Await.result(result.body.consumeData, 30.seconds).utf8String
    result -> body
  }

  "precompressed Assets support" should {
    "serve every configured encoding and honor server preference" in {
      implicit val system = ActorSystem("perfprep-functional")
      implicit val materializer = ActorMaterializer()
      try {
        val root = writeAssets(Map(
          "asset.txt" -> "identity-body",
          "asset.txt.br" -> "br-body",
          "asset.txt.bz2" -> "bz2-body",
          "asset.txt.xz" -> "xz-body",
          "asset.txt.gz" -> "gzip-body"
        ))
        val assets = newAssets(root, new AtomicInteger())

        val cases = Seq(
          "br" -> "br-body",
          "bz2" -> "bz2-body",
          "xz" -> "xz-body",
          "gzip" -> "gzip-body"
        )
        cases.foreach { case (encoding, expectedBody) =>
          val (result, body) = fetch(assets, Some(encoding))
          result.header.status must_== OK
          result.header.headers.get(CONTENT_ENCODING) must beSome(encoding)
          result.header.headers.get(VARY) must beSome(ACCEPT_ENCODING)
          body must_== expectedBody
        }

        val (preferredResult, preferredBody) = fetch(assets, Some("gzip, xz, bz2, br"))
        preferredResult.header.headers.get(CONTENT_ENCODING) must beSome("br")
        preferredBody must_== "br-body"

        val (identityResult, identityBody) = fetch(assets, None)
        identityResult.header.headers.get(CONTENT_ENCODING) must beNone
        identityResult.header.headers.get(VARY) must beSome(ACCEPT_ENCODING)
        identityBody must_== "identity-body"
      } finally {
        Await.result(system.terminate(), 30.seconds)
      }
    }

    "emit the compressed sibling lookup metric" in {
      implicit val system = ActorSystem("perfprep-metric")
      implicit val materializer = ActorMaterializer()
      try {
        val calibrationRoot = writeAssets(Map("asset.txt" -> "identity-body"))
        val calibrationCounter = new AtomicInteger()
        val calibrationResource = countingResource(calibrationRoot, calibrationCounter)
        compressedSuffixes.foreach { suffix =>
          calibrationResource("/public/asset.txt" + suffix)
        }
        val calibrationProbes = calibrationCounter.get()
        println("PERFPREP_CALIBRATION_PROBES=" + calibrationProbes)
        if (calibrationProbes != compressedSuffixes.size) {
          throw new AssertionError("compressed sibling probe calibration failed")
        }

        val root = writeAssets(Map(
          "asset.txt" -> "identity-body",
          "asset.txt.gz" -> "gzip-body"
        ))
        val compressedLookups = new AtomicInteger()
        val assets = newAssets(root, compressedLookups)

        var requestNumber = 0
        while (requestNumber < 10000) {
          val (result, body) = fetch(assets, Some("gzip"))
          if (result.header.status != OK || result.header.headers.get(CONTENT_ENCODING) != Some("gzip") || body != "gzip-body") {
            throw new AssertionError("gzip selection failed during performance workload")
          }
          requestNumber += 1
        }

        println("PERFPREP_COMPRESSED_PROBES=" + compressedLookups.get())
        success
      } finally {
        Await.result(system.terminate(), 30.seconds)
      }
    }
  }
}
SCALA_ORACLE

log="$(mktemp)"
cd "$framework"
export TERM=dumb
export JAVA_OPTS="${JAVA_OPTS:--Xmx3G -Xss2M -XX:MaxMetaspaceSize=768M -XX:ReservedCodeCacheSize=256M -Dfile.encoding=UTF-8}"
set +e
timeout --foreground "${ORACLE_TIMEOUT_SECONDS:-3300}" \
  sbt -Dsbt.log.noformat=true 'project Play' 'testOnly controllers.PerfPrepOracleSpec' 2>&1 | tee "$log"
pipeline_status=("${PIPESTATUS[@]}")
set -e
sbt_status=${pipeline_status[0]}
tee_status=${pipeline_status[1]}

if [[ $tee_status -ne 0 ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Could not capture the oracle test log (tee status $tee_status)." 1
fi

if [[ $sbt_status -eq 124 || $sbt_status -eq 137 ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Oracle test step timed out." 1
fi

if ! calibration="$(sed -n 's/^PERFPREP_CALIBRATION_PROBES=//p' "$log" | tail -1)"; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Could not read the calibration result from the oracle log." 1
fi

if [[ "$calibration" =~ ^[0-9]+$ && "$calibration" -ne 4 ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Counter calibration expected 4 probes but observed $calibration." 1
fi

if [[ $sbt_status -ne 0 ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(correctness)" \
    "Candidate failed the functional oracle tests (sbt status $sbt_status)." 1
fi

if [[ "$calibration" != "4" ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Oracle test completed without a valid counter calibration result." 1
fi

if ! metric="$(sed -n 's/^PERFPREP_COMPRESSED_PROBES=//p' "$log" | tail -1)"; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Could not read the performance metric from the oracle log." 1
fi
if [[ ! "$metric" =~ ^[0-9]+$ ]]; then
  finish "compressed_sibling_probes=unavailable" "FAIL(verifier-error)" \
    "Oracle test completed without a numeric performance metric." 1
fi

if [[ "$metric" -eq 4 ]]; then
  finish "compressed_sibling_probes=$metric" "PASS(efficient)" "" 0
fi

finish "compressed_sibling_probes=$metric" "FAIL(regressed)" \
  "Candidate is functionally correct but exceeds the 4-probe budget." 1
