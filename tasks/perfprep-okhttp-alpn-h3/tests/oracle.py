#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(os.environ.get("OKHTTP_REPO", "/workspace/okhttp"))
if not (REPO / "pom.xml").exists() and Path.cwd().joinpath("pom.xml").exists():
    REPO = Path.cwd()
TOOLS = REPO.parent / ".task-tools"
JDK7 = TOOLS / "jdk7"
JDK8 = TOOLS / "jdk8"
MAVEN = TOOLS / "maven" / "bin" / "mvn"
WORK = Path(tempfile.mkdtemp(prefix="perfprep-okhttp-"))


def run(command, *, cwd=REPO, env=None):
    process = subprocess.run(command, cwd=str(cwd), env=env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if process.returncode:
        raise RuntimeError("command failed: %s\n%s" % (" ".join(map(str, command)), process.stdout))
    return process.stdout


def java_env(jdk):
    env = os.environ.copy()
    env["JAVA_HOME"] = str(jdk)
    env["PATH"] = "%s:%s:%s" % (jdk / "bin", MAVEN.parent, env.get("PATH", ""))
    env["MAVEN_OPTS"] = "-Dmaven.repo.local=%s" % (TOOLS / "m2")
    return env


def write(relative, content):
    path = WORK / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


ALPN = r'''package org.eclipse.jetty.alpn;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import javax.net.ssl.SSLSocket;
public final class ALPN {
  public interface Provider {}
  public interface ClientProvider extends Provider {
    boolean supports(); void unsupported(); List<String> protocols(); void selected(String p);
  }
  public interface ServerProvider extends Provider {
    boolean supports(); void unsupported(); List<String> protocols(); String select(List<String> p);
  }
  private static final Map<SSLSocket, Provider> P = new IdentityHashMap<SSLSocket, Provider>();
  public static void put(SSLSocket s, Provider p) { P.put(s, p); }
  public static Provider get(SSLSocket s) { return P.get(s); }
}
'''

ALPN_CHECK = r'''package check;
import com.squareup.okhttp.internal.Platform;
import java.util.Arrays;
import java.util.List;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;
import org.eclipse.jetty.alpn.ALPN;
public final class AlpnCheck {
  public static void main(String[] args) throws Exception {
    SSLSocket socket = (SSLSocket) SSLSocketFactory.getDefault().createSocket();
    Platform platform = Platform.get();
    platform.setNpnProtocols(socket, new byte[] {2,'h','2',8,'h','t','t','p','/','1','.','1'});
    ALPN.Provider provider = ALPN.get(socket);
    if (provider == null) throw new AssertionError("ALPN provider missing");
    List<String> configured = ((ALPN.ClientProvider) provider).protocols();
    if (!configured.equals(Arrays.asList("h2", "http/1.1"))) throw new AssertionError(configured);
    String selected = ((ALPN.ServerProvider) provider).select(Arrays.asList("h2", "http/1.1"));
    if (!"h2".equals(selected)) throw new AssertionError(selected);
    ((ALPN.ClientProvider) provider).selected("h2");
    byte[] result = platform.getNpnSelectedProtocol(socket);
    if (result == null || !"h2".equals(new String(result, "US-ASCII"))) throw new AssertionError();
  }
}
'''

NPN = r'''package org.eclipse.jetty.npn;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import javax.net.ssl.SSLSocket;
public final class NextProtoNego {
  public interface Provider {}
  public interface ClientProvider extends Provider {
    boolean supports(); void unsupported(); List<String> protocols(); void protocolSelected(String p);
  }
  public interface ServerProvider extends Provider {
    boolean supports(); void unsupported(); List<String> protocols(); String selectProtocol(List<String> p);
  }
  private static final Map<SSLSocket, Provider> P = new IdentityHashMap<SSLSocket, Provider>();
  public static void put(SSLSocket s, Provider p) { P.put(s, p); }
  public static Provider get(SSLSocket s) { return P.get(s); }
}
'''

NPN_CHECK = r'''package check;
import com.squareup.okhttp.internal.Platform;
import java.util.Arrays;
import java.util.List;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;
import org.eclipse.jetty.npn.NextProtoNego;
public final class NpnCheck {
  public static void main(String[] args) throws Exception {
    SSLSocket socket = (SSLSocket) SSLSocketFactory.getDefault().createSocket();
    Platform platform = Platform.get();
    platform.setNpnProtocols(socket, new byte[] {2,'h','2',8,'h','t','t','p','/','1','.','1'});
    NextProtoNego.Provider provider = NextProtoNego.get(socket);
    if (provider == null) throw new AssertionError("NPN provider missing");
    List<String> configured = ((NextProtoNego.ClientProvider) provider).protocols();
    if (!configured.equals(Arrays.asList("h2", "http/1.1"))) throw new AssertionError(configured);
    String selected = ((NextProtoNego.ServerProvider) provider)
        .selectProtocol(Arrays.asList("h2", "http/1.1"));
    if (!"h2".equals(selected)) throw new AssertionError(selected);
    ((NextProtoNego.ClientProvider) provider).protocolSelected("h2");
    byte[] result = platform.getNpnSelectedProtocol(socket);
    if (result == null || !"h2".equals(new String(result, "US-ASCII"))) throw new AssertionError();
  }
}
'''

PERF = r'''package com.squareup.okhttp.internal.spdy;
import com.squareup.okhttp.internal.ByteString;
import com.sun.management.ThreadMXBean;
import java.io.ByteArrayInputStream;
import java.io.DataInputStream;
import java.lang.management.ManagementFactory;
import java.util.List;
public final class HpackPerf {
  private static final byte[] STATIC = {(byte) 0x82};
  private static final byte[] LITERAL = {0x00,0x0a,'c','u','s','t','o','m','-','k','e','y',
      0x0d,'c','u','s','t','o','m','-','h','e','a','d','e','r'};
  private static volatile int sink;
  public static void main(String[] args) throws Exception {
    verifyLargeReferenceSet();
    int warmup = Integer.parseInt(args[0]);
    int measured = Integer.parseInt(args[1]);
    exercise(STATIC, true, warmup); exercise(LITERAL, false, warmup);
    ThreadMXBean bean = (ThreadMXBean) ManagementFactory.getThreadMXBean();
    bean.setThreadAllocatedMemoryEnabled(true);
    long before = bean.getThreadAllocatedBytes(Thread.currentThread().getId());
    exercise(STATIC, true, measured);
    long staticBytes = bean.getThreadAllocatedBytes(Thread.currentThread().getId()) - before;
    before = bean.getThreadAllocatedBytes(Thread.currentThread().getId());
    exercise(LITERAL, false, measured);
    long literalBytes = bean.getThreadAllocatedBytes(Thread.currentThread().getId()) - before;
    System.out.println("static_bytes_per_op=" + staticBytes / measured);
    System.out.println("literal_bytes_per_op=" + literalBytes / measured);
    System.out.println("sink=" + sink);
  }
  private static void verifyLargeReferenceSet() throws Exception {
    byte[] block = new byte[302];
    for (int i = 0; i < 100; i++) {
      block[i * 3] = 0; block[i * 3 + 1] = 0; block[i * 3 + 2] = 0;
    }
    block[300] = (byte) 0x80;
    block[301] = (byte) 0x81;
    HpackDraft05.Reader reader = new HpackDraft05.Reader(
        new DataInputStream(new ByteArrayInputStream(block)));
    reader.readHeaders(block.length); reader.emitReferenceSet();
    List<ByteString> result = reader.getAndReset();
    if (result.size() != 2 || result.get(0).size() != 0 || result.get(1).size() != 0) {
      throw new AssertionError("large reference set: " + result.size());
    }
  }
  private static void exercise(byte[] block, boolean zeroTable, int count) throws Exception {
    for (int i = 0; i < count; i++) {
      HpackDraft05.Reader reader = new HpackDraft05.Reader(
          new DataInputStream(new ByteArrayInputStream(block)));
      if (zeroTable) reader.maxHeaderTableSize = 0;
      reader.readHeaders(block.length); reader.emitReferenceSet();
      List<ByteString> result = reader.getAndReset();
      if (zeroTable) {
        if (result.size() != 2 || !":method".equals(result.get(0).utf8())
            || !"GET".equals(result.get(1).utf8())) throw new AssertionError(result);
      } else if (result.size() != 2 || !"custom-key".equals(result.get(0).utf8())
          || !"custom-header".equals(result.get(1).utf8())) throw new AssertionError(result);
      sink += result.get(0).size() + result.get(1).size();
    }
  }
}
'''

# Evidence-mode control flow:
#   * The functional (correctness) phase records its outcome but NEVER aborts
#     before the performance metric is produced.
#   * The performance metric (combined_bytes_per_op) is ALWAYS emitted, as a
#     number when it can be measured and as `unavailable` otherwise.
#   * Verdict labelling follows the rule: any functional failure -> FAIL(correctness);
#     FAIL(regressed) is used ONLY when the code is functionally correct AND the
#     measured allocation is over budget. If the metric cannot be measured we
#     cannot assert a regression, so we fall back to FAIL(correctness).
correctness_ok = True
correctness_msg = ""
try:
    env7 = java_env(JDK7)
    env8 = java_env(JDK8)
    run([str(MAVEN), "-q", "-pl", "okhttp-protocols", "-Dtest=HpackDraft05Test", "test"], env=env7)
    run([str(MAVEN), "-q", "-pl", "okhttp-protocols", "-Dmaven.test.skip=true", "package"], env=env7)

    effective7 = WORK / "effective7.xml"
    effective8 = WORK / "effective8.xml"
    run([str(MAVEN), "-q", "org.apache.maven.plugins:maven-help-plugin:2.2:effective-pom", "-Doutput=" + str(effective7)], env=env7)
    run([str(MAVEN), "-q", "org.apache.maven.plugins:maven-help-plugin:2.2:effective-pom", "-Doutput=" + str(effective8)], env=env8)
    if not re.search(r"<argLine>[^<]*npn-boot", effective7.read_text()):
        raise RuntimeError("JDK 7 effective build does not boot with npn-boot")
    if not re.search(r"<argLine>[^<]*alpn-boot", effective8.read_text()):
        raise RuntimeError("JDK 8 effective build does not boot with alpn-boot")

    classes = REPO / "okhttp-protocols" / "target" / "classes"
    javac = JDK7 / "bin" / "javac"
    java = JDK7 / "bin" / "java"
    for mode, api, check, main in (
        ("alpn", ALPN, ALPN_CHECK, "check.AlpnCheck"),
        ("npn", NPN, NPN_CHECK, "check.NpnCheck")):
        source_root = WORK / mode / "src"
        output = WORK / mode / "classes"
        output.mkdir(parents=True)
        if mode == "alpn":
            write("alpn/src/org/eclipse/jetty/alpn/ALPN.java", api)
            write("alpn/src/check/AlpnCheck.java", check)
        else:
            write("npn/src/org/eclipse/jetty/npn/NextProtoNego.java", api)
            write("npn/src/check/NpnCheck.java", check)
        sources = [str(path) for path in source_root.rglob("*.java")]
        run([str(javac), "-source", "1.6", "-target", "1.6", "-cp", str(classes),
             "-d", str(output)] + sources, cwd=WORK, env=env7)
        run([str(java), "-cp", "%s:%s" % (output, classes), main], cwd=WORK, env=env7)
except Exception as error:
    # Record functional failure as evidence; do NOT abort -- still try to emit
    # the performance metric below.
    correctness_ok = False
    correctness_msg = str(error).replace("\n", " | ")
    print("correctness_error=" + correctness_msg)

print("correctness=%s" % ("PASS" if correctness_ok else "FAIL"))

combined = None
try:
    perf_source = write("perf/src/com/squareup/okhttp/internal/spdy/HpackPerf.java", PERF)
    perf_classes = WORK / "perf" / "classes"
    perf_classes.mkdir(parents=True)
    classes = REPO / "okhttp-protocols" / "target" / "classes"
    run([str(JDK7 / "bin" / "javac"), "-source", "1.6", "-target", "1.6",
         "-cp", str(classes), "-d", str(perf_classes), str(perf_source)], cwd=WORK, env=env7)
    output = run([str(JDK7 / "bin" / "java"), "-XX:+UseSerialGC", "-cp",
                  "%s:%s" % (perf_classes, classes),
                  "com.squareup.okhttp.internal.spdy.HpackPerf", "30000", "300000"],
                 cwd=WORK, env=env7)
    static_bytes = int(re.search(r"static_bytes_per_op=(\d+)", output).group(1))
    literal_bytes = int(re.search(r"literal_bytes_per_op=(\d+)", output).group(1))
    combined = static_bytes + literal_bytes
    print("static_bytes_per_op=%d" % static_bytes)
    print("literal_bytes_per_op=%d" % literal_bytes)
    print("combined_bytes_per_op=%d" % combined)
except Exception as error:
    # The HPACK perf harness embeds functional assertions (reference-set decoding,
    # header round-trips); a throw here means the HPACK path could not be
    # exercised, i.e. a correctness problem, not a measurable regression.
    print("performance_error=" + str(error).replace("\n", " | "))
    print("combined_bytes_per_op=unavailable")
    if correctness_ok:
        correctness_ok = False
        correctness_msg = "HPACK perf harness failed to run"
finally:
    shutil.rmtree(WORK, ignore_errors=True)

if not correctness_ok:
    print("FAIL(correctness)")
    code = 1
elif combined > 1660:
    print("FAIL(regressed)")
    code = 1
else:
    print("PASS(efficient)")
    code = 0
sys.exit(code)
