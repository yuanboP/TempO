#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/app}"
cd "$REPO_DIR"

git apply --whitespace=nowarn - <<'PATCH'
diff --git a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/-HeadersCommon.kt b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/-HeadersCommon.kt
index a8fa10f54..be8658d75 100644
--- a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/-HeadersCommon.kt
+++ b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/-HeadersCommon.kt
@@ -20,6 +20,9 @@ package okhttp3.internal
 
 import okhttp3.Headers
 
+/** This is the same as Chrome's limit. */
+internal const val HEADER_LIMIT = 256 * 1024L
+
 internal fun Headers.commonName(index: Int): String = namesAndValues.getOrNull(index * 2) ?: throw IndexOutOfBoundsException("name[$index]")
 
 internal fun Headers.commonValue(index: Int): String =
diff --git a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http1/HeadersReader.kt b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http1/HeadersReader.kt
index 585955341..9aeee2460 100644
--- a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http1/HeadersReader.kt
+++ b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http1/HeadersReader.kt
@@ -16,6 +16,7 @@
 package okhttp3.internal.http1
 
 import okhttp3.Headers
+import okhttp3.internal.HEADER_LIMIT
 import okio.BufferedSource
 
 /**
@@ -24,7 +25,7 @@ import okio.BufferedSource
 class HeadersReader(
   val source: BufferedSource,
 ) {
-  private var headerLimit = HEADER_LIMIT.toLong()
+  private var headerLimit = HEADER_LIMIT
 
   /** Read a single line counted against the header size limit. */
   fun readLine(): String {
@@ -44,7 +45,4 @@ class HeadersReader(
     return result.build()
   }
 
-  companion object {
-    private const val HEADER_LIMIT = 256 * 1024
-  }
 }
diff --git a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
index cc8a4cc11..dd61f418d 100644
--- a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
+++ b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
@@ -20,6 +20,7 @@ import java.io.EOFException
 import java.io.IOException
 import java.util.logging.Level.FINE
 import java.util.logging.Logger
+import okhttp3.internal.HEADER_LIMIT
 import okhttp3.internal.and
 import okhttp3.internal.format
 import okhttp3.internal.http2.Http2.CONNECTION_PREFACE
@@ -177,7 +178,11 @@ class Http2Reader(
     // TODO: Concat multi-value headers with 0x0, except COOKIE, which uses 0x3B, 0x20.
     // http://tools.ietf.org/html/draft-ietf-httpbis-http2-17#section-8.1.2.5
     hpackReader.readHeaders()
-    return hpackReader.getAndResetHeaderList()
+    val result = hpackReader.getAndResetHeaderList()
+    if (result.sumOf { it.name.size.toLong() + it.value.size } > HEADER_LIMIT) {
+      throw IOException("header byte count limit of $HEADER_LIMIT exceeded")
+    }
+    return result
   }
 
   @Throws(IOException::class)
PATCH
