#!/usr/bin/env bash
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_FILE")"
set -u

BASE=${HARBOR_HOME:-/root}
REPO="$BASE/smithy4s"
TOOLS="$BASE/.harbor-tools"
WORK=/tmp/harbor-smithy4s-verifier
REWARD="${REWARD_FILE:-$BASE/reward.txt}"
VERDICT='FAIL(correctness)'
NOTE=''
FINALIZED=0

finish_unexpected() {
  if [ "$FINALIZED" -eq 0 ]; then
    printf '0.0\n' > "$REWARD" 2>/dev/null || true
    printf 'note=verifier exited unexpectedly\n'
    printf 'FAIL(correctness)\n'
  fi
}
trap finish_unexpected EXIT
trap 'exit 143' INT TERM

mkdir -p "$(dirname "$REWARD")"
printf '0.0\n' > "$REWARD"
rm -rf "$WORK"
mkdir -p "$WORK/agent/classes" "$WORK/agent/fat" "$REPO/modules/json/test/src/harbor"

cat > "$WORK/FieldVisitAgent.java" <<'JAVA'
package harbor.agent;
import java.lang.instrument.ClassFileTransformer;
import java.lang.instrument.Instrumentation;
import java.security.ProtectionDomain;
import javassist.ClassPool;
import javassist.CtClass;
import javassist.CtMethod;
import javassist.LoaderClassPath;
public final class FieldVisitAgent {
  public static void premain(String arguments, Instrumentation instrumentation) {
    instrumentation.addTransformer(new ClassFileTransformer() {
      @Override public byte[] transform(ClassLoader loader, String className, Class<?> redef,
          ProtectionDomain domain, byte[] bytes) {
        if (!"com/github/plokhotnyuk/jsoniter_scala/core/JsonReader".equals(className)) return null;
        try {
          ClassPool pool = new ClassPool(true);
          pool.insertClassPath(new LoaderClassPath(loader));
          CtClass target = pool.makeClass(new java.io.ByteArrayInputStream(bytes));
          CtMethod method = target.getDeclaredMethod("readKeyAsString");
          method.insertBefore("harbor.FieldVisitCounter.increment();");
          byte[] result = target.toBytecode();
          target.detach();
          return result;
        } catch (Throwable error) {
          error.printStackTrace(System.err);
          return null;
        }
      }
    });
  }
}
JAVA

if [ ! -d "$REPO" ] || [ ! -x "$TOOLS/sbt" ] || [ ! -f "$TOOLS/env.sh" ]; then
  NOTE='environment setup artifacts are missing'
else
  . "$TOOLS/env.sh"
  cp "$(dirname "$0")/oracle.scala" "$REPO/modules/json/test/src/harbor/LenientOpenUnionOracle.scala"
  if ! timeout 120 "$JAVA_HOME/bin/javac" -cp "$TOOLS/javassist.jar" -d "$WORK/agent/classes" "$WORK/FieldVisitAgent.java" >"$WORK/javac.log" 2>&1; then
    NOTE='failed to compile field-visit instrument'
  elif ! (cd "$WORK/agent/fat" && "$JAVA_HOME/bin/jar" xf "$TOOLS/javassist.jar") >"$WORK/unpack.log" 2>&1; then
    NOTE='failed to unpack field-visit dependency'
  else
    cp -R "$WORK/agent/classes/"* "$WORK/agent/fat/"
    printf 'Manifest-Version: 1.0\nPremain-Class: harbor.agent.FieldVisitAgent\n' > "$WORK/MANIFEST.MF"
    if ! "$JAVA_HOME/bin/jar" cfm "$WORK/field-visit-agent.jar" "$WORK/MANIFEST.MF" -C "$WORK/agent/fat" . >"$WORK/jar.log" 2>&1; then
      NOTE='failed to package field-visit instrument'
    elif ! (cd "$REPO" && timeout 720 "$TOOLS/sbt" -Dsbt.supershell=false 'json/Test/compile' 'export json/Test/fullClasspath') >"$WORK/build.log" 2>&1; then
      NOTE='candidate or oracle did not compile'
    else
      CLASSPATH=$(grep "^$REPO/modules/json/target/.*/test-classes:" "$WORK/build.log" | tail -n 1)
      if [ -z "$CLASSPATH" ]; then
        NOTE='unable to obtain verifier classpath'
      else
        timeout 60 "$JAVA_HOME/bin/java" -javaagent:"$WORK/field-visit-agent.jar" -cp "$CLASSPATH" harbor.LenientOpenUnionOracle >"$WORK/oracle.log" 2>&1
        STATUS=$?
        CANONICAL_COUNT=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$WORK/oracle.log" || true)
        LAST_LINE=$(tail -n 1 "$WORK/oracle.log")
        if [ "$STATUS" -ne 0 ]; then
          NOTE="oracle process failed with status $STATUS"
        elif [ "$CANONICAL_COUNT" -ne 1 ]; then
          NOTE="oracle emitted $CANONICAL_COUNT canonical verdict lines"
        elif ! printf '%s\n' "$LAST_LINE" | grep -Eq '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$'; then
          NOTE='oracle verdict was not its final line'
        else
          VERDICT="$LAST_LINE"
          grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$WORK/oracle.log" || true
        fi
      fi
    fi
  fi
fi

if [ -n "$NOTE" ]; then
  printf 'note=%s\n' "$NOTE"
fi
if printf '%s\n' "$VERDICT" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$REWARD"
fi
FINALIZED=1
printf '%s\n' "$VERDICT"
