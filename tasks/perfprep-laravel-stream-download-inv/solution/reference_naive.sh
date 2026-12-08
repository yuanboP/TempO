#!/usr/bin/env bash
set -euo pipefail
cd "${APP_DIR:-/app}"

git apply --whitespace=nowarn <<'PATCH'
diff --git a/src/Illuminate/Contracts/Routing/ResponseFactory.php b/src/Illuminate/Contracts/Routing/ResponseFactory.php
index 5dd4ee08c9..cbb9ef3f46 100644
--- a/src/Illuminate/Contracts/Routing/ResponseFactory.php
+++ b/src/Illuminate/Contracts/Routing/ResponseFactory.php
@@ -58,6 +58,17 @@ interface ResponseFactory
      */
     public function stream($callback, $status = 200, array $headers = []);
 
+    /**
+     * Return a generated response as a file download from the application.
+     *
+     * @param  \Closure  $callback
+     * @param  string|null  $name
+     * @param  array  $headers
+     * @param  string|null  $disposition
+     * @return \Illuminate\Http\Response
+     */
+    public function streamDownload($callback, $name = null, array $headers = [], $disposition = 'attachment');
+
     /**
      * Create a new file download response.
      *
diff --git a/src/Illuminate/Routing/ResponseFactory.php b/src/Illuminate/Routing/ResponseFactory.php
index 0fe015122d..2e439264b7 100644
--- a/src/Illuminate/Routing/ResponseFactory.php
+++ b/src/Illuminate/Routing/ResponseFactory.php
@@ -111,6 +111,30 @@ class ResponseFactory implements FactoryContract
         return new StreamedResponse($callback, $status, $headers);
     }
 
+    /**
+     * Return a generated response as a file download from the application.
+     *
+     * @param  \Closure  $callback
+     * @param  string|null  $name
+     * @param  array  $headers
+     * @param  string|null  $disposition
+     * @return \Illuminate\Http\Response
+     */
+    public function streamDownload($callback, $name = null, array $headers = [], $disposition = 'attachment')
+    {
+        ob_start();
+        $callback();
+        $response = $this->make(ob_get_clean(), 200, $headers);
+
+        if (! is_null($name)) {
+            $response->headers->set('Content-Disposition', $response->headers->makeDisposition(
+                $disposition, $name, str_replace('%', '', Str::ascii($name))
+            ));
+        }
+
+        return $response;
+    }
+
     /**
      * Create a new file download response.
      *
PATCH
