#!/usr/bin/env bash
set -uo pipefail

repo="${PLAY_REPO:-$PWD}"
if [[ -d "$repo/framework" ]]; then
  framework="$repo/framework"
elif [[ -f "$repo/build.sbt" && -d "$repo/src/play" ]]; then
  framework="$repo"
else
  echo "METRIC compressed_sibling_probes=unavailable"
  echo "VERDICT FAIL(correctness)"
  echo "Could not locate the Play Framework checkout."
  exit 1
fi

test_file="$framework/src/play/src/test/scala/play/api/controllers/PerfPrepOracleSpec.scala"
backup=""
if [[ -e "$test_file" ]]; then
  backup="$(mktemp)"
  cp "$test_file" "$backup"
fi
cleanup() {
  if [[ -n "$backup" ]]; then
    cp "$backup" "$test_file"
    rm -f "$backup"
  else
    rm -f "$test_file"
  fi
}
trap cleanup EXIT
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

  private def newAssets(root: Path, compressedLookups: AtomicInteger) = {
    val resource: String => Option[java.net.URL] = { name =>
      if (compressedSuffixes.exists(name.endsWith)) compressedLookups.incrementAndGet()
      val path = root.resolve(name.stripPrefix("/public/"))
      if (Files.isRegularFile(path)) Some(path.toUri.toURL) else None
    }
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
trap 'rm -f "$log"; cleanup' EXIT
cd "$framework"
export TERM=dumb
export JAVA_OPTS="${JAVA_OPTS:--Xmx3G -Xss2M -XX:MaxMetaspaceSize=768M -XX:ReservedCodeCacheSize=256M -Dfile.encoding=UTF-8}"
set +e
sbt -Dsbt.log.noformat=true 'project Play' 'testOnly controllers.PerfPrepOracleSpec' 2>&1 | tee "$log"
sbt_status=${PIPESTATUS[0]}
set -e

if [[ $sbt_status -ne 0 ]]; then
  echo "METRIC compressed_sibling_probes=unavailable"
  echo "VERDICT FAIL(correctness)"
  exit 1
fi

metric="$(sed -n 's/^PERFPREP_COMPRESSED_PROBES=//p' "$log" | tail -1)"
if [[ ! "$metric" =~ ^[0-9]+$ ]]; then
  echo "METRIC compressed_sibling_probes=unavailable"
  echo "VERDICT FAIL(correctness)"
  exit 1
fi

echo "METRIC compressed_sibling_probes=$metric"
if [[ "$metric" -eq 4 ]]; then
  echo "VERDICT PASS(efficient)"
  exit 0
fi

echo "VERDICT FAIL(regressed)"
exit 1
