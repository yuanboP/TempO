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
index 585955341..673f05329 100644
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
@@ -43,8 +44,4 @@ class HeadersReader(
     }
     return result.build()
   }
-
-  companion object {
-    private const val HEADER_LIMIT = 256 * 1024
-  }
 }
diff --git a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Hpack.kt b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Hpack.kt
index 454c66f1f..07fe714aa 100644
--- a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Hpack.kt
+++ b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Hpack.kt
@@ -17,6 +17,7 @@ package okhttp3.internal.http2
 
 import java.io.IOException
 import java.util.Arrays
+import okhttp3.internal.HEADER_LIMIT
 import okhttp3.internal.and
 import okhttp3.internal.http2.Header.Companion.RESPONSE_STATUS
 import okhttp3.internal.http2.Header.Companion.TARGET_AUTHORITY
@@ -130,6 +131,7 @@ object Hpack {
       private var maxDynamicTableByteCount: Int = headerTableSizeSetting,
     ) {
       private val headerList = mutableListOf<Header>()
+      private var headerListByteCount = 0L
       private val source: BufferedSource = source.buffer()
 
       // Visible for testing.
@@ -145,6 +147,7 @@ object Hpack {
       fun getAndResetHeaderList(): List<Header> {
         val result = headerList.toList()
         headerList.clear()
+        headerListByteCount = 0L
         return result
       }
 
@@ -252,13 +255,13 @@ object Hpack {
       private fun readIndexedHeader(index: Int) {
         if (isStaticHeader(index)) {
           val staticEntry = STATIC_HEADER_TABLE[index]
-          headerList.add(staticEntry)
+          addHeader(staticEntry)
         } else {
           val dynamicTableIndex = dynamicTableIndex(index - STATIC_HEADER_TABLE.size)
           if (dynamicTableIndex < 0 || dynamicTableIndex >= dynamicTable.size) {
             throw IOException("Header index too large ${index + 1}")
           }
-          headerList += dynamicTable[dynamicTableIndex]!!
+          addHeader(dynamicTable[dynamicTableIndex]!!)
         }
       }
 
@@ -269,14 +272,14 @@ object Hpack {
       private fun readLiteralHeaderWithoutIndexingIndexedName(index: Int) {
         val name = getName(index)
         val value = readByteString()
-        headerList.add(Header(name, value))
+        addHeader(Header(name, value))
       }
 
       @Throws(IOException::class)
       private fun readLiteralHeaderWithoutIndexingNewName() {
         val name = checkLowercase(readByteString())
         val value = readByteString()
-        headerList.add(Header(name, value))
+        addHeader(Header(name, value))
       }
 
       @Throws(IOException::class)
@@ -314,7 +317,7 @@ object Hpack {
         entry: Header,
       ) {
         var index = index
-        headerList.add(entry)
+        addHeader(entry)
 
         var delta = entry.hpackSize
         if (index != -1) { // Index -1 == new header.
@@ -384,6 +387,11 @@ object Hpack {
         val huffmanDecode = firstByte and 0x80 == 0x80 // 1NNNNNNN
         val length = readInt(firstByte, PREFIX_7_BITS).toLong()
 
+        // If the compressed or decompressed length exceeds the limit, don't even bother.
+        if (headerListByteCount + length > HEADER_LIMIT) {
+          throw IOException("header byte count limit of $HEADER_LIMIT exceeded")
+        }
+
         return if (huffmanDecode) {
           val decodeBuffer = Buffer()
           Huffman.decode(source, length, decodeBuffer)
@@ -392,6 +400,18 @@ object Hpack {
           source.readByteString(length)
         }
       }
+
+      @Throws(IOException::class)
+      private fun addHeader(header: Header) {
+        headerList.add(header)
+
+        val headerSize = header.name.size + header.value.size
+        val newHeaderListSize = headerListByteCount + headerSize
+        headerListByteCount = newHeaderListSize
+        if (newHeaderListSize > HEADER_LIMIT) {
+          throw IOException("header byte count limit of $HEADER_LIMIT exceeded")
+        }
+      }
     }
 
   private fun nameToFirstIndex(): Map<ByteString, Int> {
diff --git a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
index cc8a4cc11..bc3732ec4 100644
--- a/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
+++ b/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/http2/Http2Reader.kt
@@ -169,7 +169,6 @@ class Http2Reader(
     streamId: Int,
   ): List<Header> {
     continuation.left = length
-    continuation.length = continuation.left
     continuation.padding = padding
     continuation.flags = flags
     continuation.streamId = streamId
@@ -404,7 +403,6 @@ class Http2Reader(
   internal class ContinuationSource(
     private val source: BufferedSource,
   ) : Source {
-    var length: Int = 0
     var flags: Int = 0
     var streamId: Int = 0
 
@@ -440,8 +438,8 @@ class Http2Reader(
     private fun readContinuationHeader() {
       val previousStreamId = streamId
 
-      left = source.readMedium()
-      length = left
+      val length = source.readMedium()
+      left = length
       val type = source.readByte() and 0xff
       flags = source.readByte() and 0xff
       if (logger.isLoggable(FINE)) logger.fine(frameLog(true, streamId, length, type, flags))
PATCH
