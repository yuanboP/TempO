#!/usr/bin/env bash
set -euo pipefail
ROOT=${1:-$PWD}
if [ -z "${JAVA_HOME:-}" ]; then
  if [ -x /workspace/.jdk-21/bin/java ]; then
    JAVA_HOME=/workspace/.jdk-21
  else
    JAVA_HOME=$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")
  fi
fi
export JAVA_HOME PATH="$JAVA_HOME/bin:$PATH"
cd "$ROOT"
./gradlew :junit-platform-commons:jar :junit-platform-engine:jar :junit-jupiter-api:jar :junit-jupiter-engine:jar --offline --no-daemon >/tmp/oracle-gradle.log
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/providers/src/bench.ext/bench/ext" "$WORK/providers/src/bench.ext/bench/ext/keep" "$WORK/providers/src/bench.ext/bench/ext/drop" "$WORK/providers/out" "$WORK/oracle/src/bench.oracle/bench/oracle" "$WORK/oracle/out"
cat > "$WORK/providers/src/bench.ext/bench/ext/ProviderCounter.java" <<'JAVA'
package bench.ext;
import java.util.concurrent.atomic.AtomicInteger;
public final class ProviderCounter {
 public static final AtomicInteger CONSTRUCTIONS = new AtomicInteger();
 public static void constructed() {
  CONSTRUCTIONS.incrementAndGet();
  long end = System.nanoTime() + 1_000_000L;
  while (System.nanoTime() < end) { }
 }
}
JAVA
providers=()
for i in $(seq 0 4); do
 cls="Keep$i"; fq="bench.ext.keep.$cls"; providers+=("$fq")
 cat > "$WORK/providers/src/bench.ext/bench/ext/keep/$cls.java" <<JAVA
package bench.ext.keep;
public class $cls implements org.junit.jupiter.api.extension.Extension { public $cls() { bench.ext.ProviderCounter.constructed(); } }
JAVA
done
for i in $(seq 0 294); do
 cls="Drop$i"; fq="bench.ext.drop.$cls"; providers+=("$fq")
 cat > "$WORK/providers/src/bench.ext/bench/ext/drop/$cls.java" <<JAVA
package bench.ext.drop;
public class $cls implements org.junit.jupiter.api.extension.Extension { public $cls() { bench.ext.ProviderCounter.constructed(); } }
JAVA
done
{
 echo 'module bench.ext {'
 echo ' requires org.junit.jupiter.api;'
 echo ' exports bench.ext;'
 echo ' exports bench.ext.keep;'
 printf ' provides org.junit.jupiter.api.extension.Extension with\n  '
 (IFS=,; echo "${providers[*]};")
 echo '}'
} > "$WORK/providers/src/bench.ext/module-info.java"
cat > "$WORK/oracle/src/bench.oracle/module-info.java" <<'JAVA'
module bench.oracle {
 requires java.logging;
 requires org.junit.jupiter.api;
 requires org.junit.jupiter.engine;
 requires org.junit.platform.engine;
 requires bench.ext;
}
JAVA
cat > "$WORK/oracle/src/bench.oracle/bench/oracle/OracleMain.java" <<'JAVA'
package bench.oracle;
import bench.ext.ProviderCounter;
import java.nio.file.Path;
import java.util.*;
import java.util.function.Function;
import java.util.logging.*;
import org.junit.jupiter.api.extension.Extension;
import org.junit.jupiter.engine.config.DefaultJupiterConfiguration;
import org.junit.jupiter.engine.config.JupiterConfiguration;
import org.junit.jupiter.engine.extension.MutableExtensionRegistry;
import org.junit.platform.engine.ConfigurationParameters;
import org.junit.platform.engine.TestDescriptor;
import org.junit.platform.engine.reporting.OutputDirectoryProvider;
public class OracleMain {
 static final String ENABLED="junit.jupiter.extensions.autodetection.enabled";
 static final String INCLUDE="junit.jupiter.extensions.autodetection.include";
 static final String EXCLUDE="junit.jupiter.extensions.autodetection.exclude";
 static class Params implements ConfigurationParameters {
  final Map<String,String> values; Params(Map<String,String> values){this.values=values;}
  public Optional<String> get(String key){return Optional.ofNullable(values.get(key));}
  public Optional<Boolean> getBoolean(String key){return get(key).map(Boolean::parseBoolean);}
  public int size(){return values.size();}
  public Set<String> keySet(){return values.keySet();}
 }
 static final OutputDirectoryProvider OUTPUT = new OutputDirectoryProvider(){
  public Path getRootDirectory(){return Path.of("build");}
  public Path createOutputDirectory(TestDescriptor descriptor){return getRootDirectory();}
 };
 static JupiterConfiguration config(Map<String,String> values){return new DefaultJupiterConfiguration(new Params(values), OUTPUT);}
 static void require(boolean condition,String message){if(!condition)throw new AssertionError(message);}
 public static void main(String[] args) {
  JupiterConfiguration defaults=config(Map.of());
  require(defaults.getExtensionAutoDetectionFilter().test(bench.ext.keep.Keep0.class),"default must include all");
  JupiterConfiguration overlap=config(Map.of(INCLUDE,"bench.ext.keep.*",EXCLUDE,"bench.ext.keep.Keep0"));
  require(!overlap.getExtensionAutoDetectionFilter().test(bench.ext.keep.Keep0.class),"exclude must win overlap");
  require(overlap.getExtensionAutoDetectionFilter().test(bench.ext.keep.Keep1.class),"include pattern failed");
  Map<String,String> values=Map.of(ENABLED,"true",INCLUDE,"bench.ext.keep.*",EXCLUDE,"bench.ext.drop.*");
  Logger jul=Logger.getLogger("org.junit.jupiter.engine.extension.MutableExtensionRegistry");
  jul.setLevel(Level.CONFIG);
  jul.setUseParentHandlers(false);
  List<Long> measured=new ArrayList<>();
  int observed=-1;
  for(int iteration=0;iteration<40;iteration++){
   ProviderCounter.CONSTRUCTIONS.set(0);
   final int[] logs={0};
   Handler handler=new Handler(){public void publish(LogRecord record){if(record.getLevel()==Level.CONFIG && record.getMessage().contains("Excluded auto-detected extensions"))logs[0]++;}public void flush(){}public void close(){}};
   jul.addHandler(handler);
   long start=System.nanoTime();
   MutableExtensionRegistry registry=MutableExtensionRegistry.createRegistryWithDefaultExtensions(config(values));
   long elapsed=System.nanoTime()-start;
   jul.removeHandler(handler);
   List<String> selected=registry.stream(Extension.class).map(e->e.getClass().getName()).filter(n->n.startsWith("bench.ext.")).sorted().toList();
   require(selected.size()==5 && selected.stream().allMatch(n->n.startsWith("bench.ext.keep.")),"wrong selected providers: "+selected);
   require(logs[0]==1,"expected one exclusion log, got "+logs[0]);
   observed=ProviderCounter.CONSTRUCTIONS.get();
   if(iteration>=10)measured.add(elapsed);
  }
  Collections.sort(measured);
  long p50=measured.get(measured.size()/2);
  System.out.println("METRIC constructors="+observed+" p50_ns="+p50+" functional=PASS logs=1");
 }
}
JAVA
MP=$(printf '%s:' junit-platform-commons/build/libs/*.jar junit-platform-engine/build/libs/*.jar junit-jupiter-api/build/libs/*.jar junit-jupiter-engine/build/libs/*.jar)
API_GUARD=$(find "$ROOT/.benchmark-deps" -name 'apiguardian-api-*.jar' -print -quit)
OPEN_TEST=$(find "$ROOT/.benchmark-deps" -name 'opentest4j-*.jar' -print -quit)
MP="$MP$API_GUARD:$OPEN_TEST"
javac --release 21 --module-path "$MP" --module-source-path "$WORK/providers/src" -d "$WORK/providers/out" -m bench.ext
jar --create --file "$WORK/bench.ext.jar" -C "$WORK/providers/out/bench.ext" .
MP="$MP:$WORK/bench.ext.jar"
javac --release 21 --module-path "$MP" --add-exports org.junit.jupiter.engine/org.junit.jupiter.engine.config=bench.oracle --add-exports org.junit.jupiter.engine/org.junit.jupiter.engine.extension=bench.oracle --module-source-path "$WORK/oracle/src" -d "$WORK/oracle/out" -m bench.oracle
jar --create --file "$WORK/bench.oracle.jar" --main-class bench.oracle.OracleMain -C "$WORK/oracle/out/bench.oracle" .
MP="$MP:$WORK/bench.oracle.jar"
results=()
for fork in 1 2 3; do
  line=$(java --module-path "$MP" --add-exports org.junit.jupiter.engine/org.junit.jupiter.engine.config=bench.oracle --add-exports org.junit.jupiter.engine/org.junit.jupiter.engine.extension=bench.oracle -m bench.oracle)
  echo "fork=$fork $line"
  results+=("$line")
done
printf '%s\n' "${results[@]}" | python3 -c '
import re, statistics, sys
rows=[]
for line in sys.stdin:
    match=re.search(r"constructors=(\d+) p50_ns=(\d+) functional=PASS logs=(\d+)", line)
    if not match:
        print("FAIL(functional): malformed oracle output")
        raise SystemExit(2)
    rows.append(tuple(map(int, match.groups())))
constructors=max(row[0] for row in rows)
p50=statistics.median(row[1] for row in rows)
logs=min(row[2] for row in rows)
print(f"metric.provider_constructors={constructors}")
print(f"metric.p50_registry_ms={p50 / 1_000_000:.3f}")
print(f"metric.exclusion_logs_per_registry={logs}")
if constructors == 5 and logs == 1:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
'
