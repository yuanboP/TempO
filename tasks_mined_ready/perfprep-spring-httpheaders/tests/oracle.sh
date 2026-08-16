#!/usr/bin/env bash
set -uo pipefail

REPO_DIR="${1:-${REPO_DIR:-/app}}"
TEST_SOURCE="$REPO_DIR/spring-web/src/test/java/org/springframework/http/HttpHeadersOracleTests.java"
JMH_SOURCE="$REPO_DIR/spring-web/src/jmh/java/org/springframework/http/HttpHeadersPerformanceBenchmark.java"
CORRECTNESS_RESULT="/tmp/httpheaders-oracle-correctness.txt"
JMH_RESULT="/tmp/httpheaders-oracle-jmh.json"
CORRECTNESS_LOG="/tmp/httpheaders-oracle-correctness.log"
JMH_BUILD_LOG="/tmp/httpheaders-oracle-jmh-build.log"
JMH_RUN_LOG="/tmp/httpheaders-oracle-jmh-run.log"

set_reward() {
  if [ -d /logs/verifier ]; then
    printf '%s\n' "$1" > /logs/verifier/reward.txt
  fi
}

fail_correctness() {
  echo "FAIL(correctness)"
  set_reward 0
  exit 1
}

if [ ! -x "$REPO_DIR/gradlew" ]; then
  echo "Repository not found at $REPO_DIR"
  fail_correctness
fi

mkdir -p "$(dirname "$TEST_SOURCE")" "$(dirname "$JMH_SOURCE")"
cat > "$TEST_SOURCE" <<'JAVA_FUNCTIONAL'
package org.springframework.http;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.AbstractMap;
import java.util.AbstractSet;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.NoSuchElementException;
import java.util.Objects;
import java.util.Set;

import org.springframework.util.LinkedCaseInsensitiveMap;
import org.junit.jupiter.api.Test;
import org.springframework.util.MultiValueMap;

public final class HttpHeadersOracleTests {

	private static volatile long blackhole;

	@Test
	void correctness() throws Exception {
		runCorrectness();
		write(Path.of("/tmp/httpheaders-oracle-correctness.txt"), "correctness=pass\n");
	}

	@Test
	void performance() throws Exception {
		runPerformance(Path.of("/tmp/httpheaders-oracle-performance.txt"));
	}

	public static void main(String[] args) throws Exception {
		if (args.length != 2) {
			throw new IllegalArgumentException("usage: HttpHeadersOracle <correctness|performance> <result-file>");
		}
		Path result = Path.of(args[1]);
		if (args[0].equals("correctness")) {
			runCorrectness();
			write(result, "correctness=pass\n");
		}
		else if (args[0].equals("performance")) {
			runPerformance(result);
		}
		else {
			throw new IllegalArgumentException("unknown mode: " + args[0]);
		}
	}

	private static void runCorrectness() {
		int logicalCount = 4096;
		NativeHeadersMap nativeHeaders = workload(logicalCount);
		HttpHeaders headers = new HttpHeaders(nativeHeaders);
		Set<Map.Entry<String, List<String>>> view = headers.headerSet();
		require(view.size() == logicalCount, "headerSet size was " + view.size());

		Set<String> normalized = new java.util.HashSet<>();
		Iterator<Map.Entry<String, List<String>>> iterator = view.iterator();
		for (int index = 0; index < logicalCount; index++) {
			require(iterator.hasNext(), "iteration ended at " + index);
			Map.Entry<String, List<String>> entry = iterator.next();
			String expected = firstName(index);
			require(entry.getKey().equals(expected), "first spelling/order mismatch at " + index + ": " + entry.getKey());
			require(normalized.add(entry.getKey().toLowerCase(Locale.ROOT)), "duplicate logical name: " + entry.getKey());
			require(entry.getValue().equals(List.of("value-" + index)), "wrong values for " + entry.getKey());
		}
		require(!iterator.hasNext(), "iteration returned extra entries");

		Iterator<Map.Entry<String, List<String>>> mutationIterator = view.iterator();
		expectIllegalState(mutationIterator::remove, "remove before next");
		Map.Entry<String, List<String>> replaced = mutationIterator.next();
		List<String> replacement = new ArrayList<>(List.of("replacement"));
		List<String> previous = replaced.setValue(replacement);
		require(previous.equals(List.of("value-0")), "setValue returned wrong previous values");
		require(replaced.getValue() == replacement, "entry did not expose replacement list");
		require(nativeHeaders.get(variantName(0)) == replacement, "setValue did not update native lookup");

		Map.Entry<String, List<String>> removed = mutationIterator.next();
		String removedName = removed.getKey();
		mutationIterator.remove();
		require(!nativeHeaders.containsKey(removedName), "iterator.remove did not remove logical header");
		require(!nativeHeaders.keySet().contains(firstName(1)), "first native spelling remains after remove");
		require(!nativeHeaders.keySet().contains(variantName(1)), "variant native spelling remains after remove");
		expectIllegalState(mutationIterator::remove, "double remove");

		HttpHeaders ordinary = new HttpHeaders();
		ordinary.add("X-One", "a");
		ordinary.add("x-one", "b");
		require(ordinary.headerSet().size() == 1, "default backing map produced duplicates");
		Map.Entry<String, List<String>> ordinaryEntry = ordinary.headerSet().iterator().next();
		require(ordinaryEntry.getKey().equals("X-One"), "default map lost first spelling");
		require(ordinaryEntry.getValue().equals(List.of("a", "b")), "default map values incorrect");
	}

	private static void runPerformance(Path result) throws IOException {
		int logicalCount = 4096;
		NativeHeadersMap nativeHeaders = workload(logicalCount);
		HttpHeaders headers = new HttpHeaders(nativeHeaders);
		for (int index = 0; index < 8; index++) {
			consumeCandidate(headers);
			consumeReference(nativeHeaders);
		}
		long[] candidate = new long[11];
		long[] reference = new long[11];
		for (int index = 0; index < candidate.length; index++) {
			if ((index & 1) == 0) {
				candidate[index] = timeCandidate(headers);
				reference[index] = timeReference(nativeHeaders);
			}
			else {
				reference[index] = timeReference(nativeHeaders);
				candidate[index] = timeCandidate(headers);
			}
		}
		long candidateMedian = median(candidate);
		long referenceMedian = median(reference);
		double slowdown = (double) candidateMedian / referenceMedian;
		String text = "logical_names=" + logicalCount + "\n"
				+ "native_names=" + (logicalCount * 2) + "\n"
				+ "candidate_median_ns=" + candidateMedian + "\n"
				+ "reference_median_ns=" + referenceMedian + "\n"
				+ "slowdown=" + String.format(Locale.ROOT, "%.4f", slowdown) + "\n"
				+ "blackhole=" + blackhole + "\n";
		write(result, text);
	}

	private static long timeCandidate(HttpHeaders headers) {
		long start = System.nanoTime();
		consumeCandidate(headers);
		return System.nanoTime() - start;
	}

	private static long timeReference(NativeHeadersMap headers) {
		long start = System.nanoTime();
		consumeReference(headers);
		return System.nanoTime() - start;
	}

	private static void consumeCandidate(HttpHeaders headers) {
		long value = 0;
		Set<Map.Entry<String, List<String>>> entries = headers.headerSet();
		for (Map.Entry<String, List<String>> entry : entries) {
			value += entry.getKey().length();
			value += entry.getValue().size();
		}
		if (entries.size() != 4096) {
			throw new AssertionError("performance view size changed: " + entries.size());
		}
		blackhole ^= value;
	}

	private static void consumeReference(NativeHeadersMap headers) {
		long value = 0;
		Set<Map.Entry<String, List<String>>> entries = new ReferenceEntrySet(headers);
		for (Map.Entry<String, List<String>> entry : entries) {
			value += entry.getKey().length();
			value += entry.getValue().size();
		}
		blackhole ^= value;
	}

	private static long median(long[] values) {
		long[] copy = values.clone();
		java.util.Arrays.sort(copy);
		return copy[copy.length / 2];
	}

	private static NativeHeadersMap workload(int logicalCount) {
		NativeHeadersMap headers = new NativeHeadersMap(logicalCount * 2);
		for (int index = 0; index < logicalCount; index++) {
			headers.addNative(firstName(index), List.of("value-" + index));
		}
		for (int index = 0; index < logicalCount; index++) {
			headers.addNative(variantName(index), headers.get(firstName(index)));
		}
		return headers;
	}

	private static String firstName(int index) {
		return String.format(Locale.ROOT, "X-Header-%04d", index);
	}

	private static String variantName(int index) {
		return String.format(Locale.ROOT, "x-hEADER-%04d", index);
	}

	private static void require(boolean condition, String message) {
		if (!condition) {
			throw new AssertionError(message);
		}
	}

	private static void expectIllegalState(Runnable operation, String description) {
		try {
			operation.run();
			throw new AssertionError(description + " did not throw IllegalStateException");
		}
		catch (IllegalStateException expected) {
		}
	}

	private static void write(Path path, String text) throws IOException {
		Files.writeString(path, text, StandardCharsets.UTF_8);
	}

	private static final class ReferenceEntrySet extends AbstractSet<Map.Entry<String, List<String>>> {

		private final NativeHeadersMap headers;
		private final Set<String> names;

		ReferenceEntrySet(NativeHeadersMap headers) {
			this.headers = headers;
			this.names = Collections.newSetFromMap(new LinkedCaseInsensitiveMap<>(headers.size(), Locale.ROOT));
			for (String name : headers.keySet()) {
				if (!this.names.contains(name)) {
					this.names.add(name);
				}
			}
		}

		@Override
		public Iterator<Map.Entry<String, List<String>>> iterator() {
			Iterator<String> iterator = this.names.iterator();
			return new Iterator<>() {
				@Override
				public boolean hasNext() {
					return iterator.hasNext();
				}

				@Override
				public Map.Entry<String, List<String>> next() {
					String key = iterator.next();
					return new AbstractMap.SimpleImmutableEntry<>(key, Objects.requireNonNull(headers.get(key)));
				}
			};
		}

		@Override
		public int size() {
			return this.names.size();
		}
	}

	private static final class NativeHeadersMap extends AbstractMap<String, List<String>>
			implements MultiValueMap<String, String> {

		private final LinkedHashMap<String, List<String>> nativeEntries;
		private final HashMap<String, List<String>> normalizedEntries;

		NativeHeadersMap(int expectedSize) {
			this.nativeEntries = new LinkedHashMap<>(expectedSize);
			this.normalizedEntries = new HashMap<>(expectedSize);
		}

		void addNative(String name, List<String> values) {
			this.nativeEntries.put(name, values);
			this.normalizedEntries.putIfAbsent(normalize(name), values);
		}

		@Override
		public List<String> get(Object key) {
			return (key instanceof String name ? this.normalizedEntries.get(normalize(name)) : null);
		}

		@Override
		public boolean containsKey(Object key) {
			return (key instanceof String name && this.normalizedEntries.containsKey(normalize(name)));
		}

		@Override
		public List<String> put(String key, List<String> value) {
			String normalized = normalize(key);
			List<String> previous = this.normalizedEntries.put(normalized, value);
			boolean found = false;
			for (Map.Entry<String, List<String>> entry : this.nativeEntries.entrySet()) {
				if (normalize(entry.getKey()).equals(normalized)) {
					entry.setValue(value);
					found = true;
				}
			}
			if (!found) {
				this.nativeEntries.put(key, value);
			}
			return previous;
		}

		@Override
		public List<String> remove(Object key) {
			if (!(key instanceof String name)) {
				return null;
			}
			String normalized = normalize(name);
			List<String> previous = this.normalizedEntries.remove(normalized);
			this.nativeEntries.keySet().removeIf(candidate -> normalize(candidate).equals(normalized));
			return previous;
		}

		@Override
		public void clear() {
			this.nativeEntries.clear();
			this.normalizedEntries.clear();
		}

		@Override
		public int size() {
			return this.nativeEntries.size();
		}

		@Override
		public Set<String> keySet() {
			return this.nativeEntries.keySet();
		}

		@Override
		public Collection<List<String>> values() {
			return this.nativeEntries.values();
		}

		@Override
		public Set<Map.Entry<String, List<String>>> entrySet() {
			return this.nativeEntries.entrySet();
		}

		@Override
		public String getFirst(String key) {
			List<String> values = get(key);
			return (values == null || values.isEmpty() ? null : values.get(0));
		}

		@Override
		public void add(String key, String value) {
			List<String> values = get(key);
			if (values == null) {
				values = new ArrayList<>();
				put(key, values);
			}
			values.add(value);
		}

		@Override
		public void addAll(String key, List<? extends String> values) {
			List<String> current = get(key);
			if (current == null) {
				current = new ArrayList<>();
				put(key, current);
			}
			current.addAll(values);
		}

		@Override
		public void addAll(MultiValueMap<String, String> values) {
			values.forEach(this::addAll);
		}

		@Override
		public void set(String key, String value) {
			put(key, new ArrayList<>(List.of(value)));
		}

		@Override
		public void setAll(Map<String, String> values) {
			values.forEach(this::set);
		}

		@Override
		public Map<String, String> toSingleValueMap() {
			Map<String, String> result = new LinkedHashMap<>();
			this.nativeEntries.forEach((key, values) -> result.put(key, values.isEmpty() ? null : values.get(0)));
			return result;
		}

		private static String normalize(String value) {
			return value.toLowerCase(Locale.ROOT);
		}
	}
}
JAVA_FUNCTIONAL
cat > "$JMH_SOURCE" <<'JAVA_JMH'
package org.springframework.http;

import java.util.AbstractMap;
import java.util.AbstractSet;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.TimeUnit;

import org.openjdk.jmh.annotations.Benchmark;
import org.openjdk.jmh.annotations.BenchmarkMode;
import org.openjdk.jmh.annotations.Fork;
import org.openjdk.jmh.annotations.Level;
import org.openjdk.jmh.annotations.Measurement;
import org.openjdk.jmh.annotations.Mode;
import org.openjdk.jmh.annotations.OutputTimeUnit;
import org.openjdk.jmh.annotations.Scope;
import org.openjdk.jmh.annotations.Setup;
import org.openjdk.jmh.annotations.State;
import org.openjdk.jmh.annotations.Warmup;
import org.openjdk.jmh.infra.Blackhole;

import org.springframework.util.LinkedCaseInsensitiveMap;
import org.springframework.util.MultiValueMap;

@BenchmarkMode(Mode.AverageTime)
@OutputTimeUnit(TimeUnit.MILLISECONDS)
@Warmup(iterations = 3, time = 200, timeUnit = TimeUnit.MILLISECONDS)
@Measurement(iterations = 5, time = 200, timeUnit = TimeUnit.MILLISECONDS)
@Fork(3)
public class HttpHeadersPerformanceBenchmark {

	@Benchmark
	public void candidate(BenchmarkState state, Blackhole blackhole) {
		Set<Map.Entry<String, List<String>>> entries = state.headers.headerSet();
		for (Map.Entry<String, List<String>> entry : entries) {
			blackhole.consume(entry.getKey());
			blackhole.consume(entry.getValue());
		}
		blackhole.consume(entries.size());
	}

	@Benchmark
	public void reference(BenchmarkState state, Blackhole blackhole) {
		Set<Map.Entry<String, List<String>>> entries = new ReferenceEntrySet(state.nativeHeaders);
		for (Map.Entry<String, List<String>> entry : entries) {
			blackhole.consume(entry.getKey());
			blackhole.consume(entry.getValue());
		}
		blackhole.consume(entries.size());
	}

	@State(Scope.Benchmark)
	public static class BenchmarkState {

		NativeHeadersMap nativeHeaders;
		HttpHeaders headers;

		@Setup(Level.Trial)
		public void setup() {
			this.nativeHeaders = workload(4096);
			this.headers = new HttpHeaders(this.nativeHeaders);
		}
	}

	private static NativeHeadersMap workload(int logicalCount) {
		NativeHeadersMap headers = new NativeHeadersMap(logicalCount * 2);
		for (int index = 0; index < logicalCount; index++) {
			headers.addNative(firstName(index), List.of("value-" + index));
		}
		for (int index = 0; index < logicalCount; index++) {
			headers.addNative(variantName(index), headers.get(firstName(index)));
		}
		return headers;
	}

	private static String firstName(int index) {
		return String.format(Locale.ROOT, "X-Header-%04d", index);
	}

	private static String variantName(int index) {
		return String.format(Locale.ROOT, "x-hEADER-%04d", index);
	}

	private static final class ReferenceEntrySet extends AbstractSet<Map.Entry<String, List<String>>> {

		private final NativeHeadersMap headers;
		private final Set<String> names;

		ReferenceEntrySet(NativeHeadersMap headers) {
			this.headers = headers;
			this.names = Collections.newSetFromMap(new LinkedCaseInsensitiveMap<>(headers.size(), Locale.ROOT));
			for (String name : headers.keySet()) {
				if (!this.names.contains(name)) {
					this.names.add(name);
				}
			}
		}

		@Override
		public Iterator<Map.Entry<String, List<String>>> iterator() {
			Iterator<String> iterator = this.names.iterator();
			return new Iterator<>() {
				@Override
				public boolean hasNext() {
					return iterator.hasNext();
				}

				@Override
				public Map.Entry<String, List<String>> next() {
					String key = iterator.next();
					return new AbstractMap.SimpleEntry<>(key, Objects.requireNonNull(headers.get(key)));
				}
			};
		}

		@Override
		public int size() {
			return this.names.size();
		}
	}

	static final class NativeHeadersMap extends AbstractMap<String, List<String>> implements MultiValueMap<String, String> {

		private final LinkedHashMap<String, List<String>> nativeEntries;
		private final HashMap<String, List<String>> normalizedEntries;

		NativeHeadersMap(int expectedSize) {
			this.nativeEntries = new LinkedHashMap<>(expectedSize);
			this.normalizedEntries = new HashMap<>(expectedSize);
		}

		void addNative(String name, List<String> values) {
			this.nativeEntries.put(name, values);
			this.normalizedEntries.putIfAbsent(normalize(name), values);
		}

		@Override public List<String> get(Object key) { return key instanceof String name ? this.normalizedEntries.get(normalize(name)) : null; }
		@Override public boolean containsKey(Object key) { return key instanceof String name && this.normalizedEntries.containsKey(normalize(name)); }
		@Override public List<String> put(String key, List<String> value) { throw new UnsupportedOperationException(); }
		@Override public List<String> remove(Object key) { throw new UnsupportedOperationException(); }
		@Override public void clear() { this.nativeEntries.clear(); this.normalizedEntries.clear(); }
		@Override public int size() { return this.nativeEntries.size(); }
		@Override public Set<String> keySet() { return this.nativeEntries.keySet(); }
		@Override public Collection<List<String>> values() { return this.nativeEntries.values(); }
		@Override public Set<Map.Entry<String, List<String>>> entrySet() { return this.nativeEntries.entrySet(); }
		@Override public String getFirst(String key) { List<String> values = get(key); return values == null || values.isEmpty() ? null : values.get(0); }
		@Override public void add(String key, String value) { throw new UnsupportedOperationException(); }
		@Override public void addAll(String key, List<? extends String> values) { throw new UnsupportedOperationException(); }
		@Override public void addAll(MultiValueMap<String, String> values) { throw new UnsupportedOperationException(); }
		@Override public void set(String key, String value) { throw new UnsupportedOperationException(); }
		@Override public void setAll(Map<String, String> values) { throw new UnsupportedOperationException(); }
		@Override public Map<String, String> toSingleValueMap() { throw new UnsupportedOperationException(); }

		private static String normalize(String value) {
			return value.toLowerCase(Locale.ROOT);
		}
	}
}
JAVA_JMH

rm -f "$CORRECTNESS_RESULT" "$JMH_RESULT"
rm -rf "$REPO_DIR/spring-web/build/test-results/test" "$REPO_DIR/spring-web/build/reports/tests/test"
cd "$REPO_DIR"
if ! ./gradlew --offline --no-daemon --no-build-cache --console=plain :spring-web:test \
    --tests org.springframework.http.HttpHeadersOracleTests.correctness >"$CORRECTNESS_LOG" 2>&1; then
  tail -n 120 "$CORRECTNESS_LOG"
  fail_correctness
fi
if ! grep -qx 'correctness=pass' "$CORRECTNESS_RESULT"; then
  tail -n 120 "$CORRECTNESS_LOG"
  fail_correctness
fi
echo "CORRECTNESS pass"

if ! ./gradlew --offline --no-daemon --console=plain :spring-web:jmhJar >"$JMH_BUILD_LOG" 2>&1; then
  tail -n 120 "$JMH_BUILD_LOG"
  echo "FAIL(performance-unavailable)"
  set_reward 0
  exit 1
fi

JMH_JAR="$(find "$REPO_DIR/spring-web/build/libs" -name '*-jmh.jar' -print -quit)"
if [ -z "$JMH_JAR" ]; then
  echo "JMH jar not found"
  echo "FAIL(performance-unavailable)"
  set_reward 0
  exit 1
fi
if ! java -jar "$JMH_JAR" 'org.springframework.http.HttpHeadersPerformanceBenchmark' \
    -rf json -rff "$JMH_RESULT" >"$JMH_RUN_LOG" 2>&1; then
  tail -n 120 "$JMH_RUN_LOG"
  echo "FAIL(performance-unavailable)"
  set_reward 0
  exit 1
fi

python3 - "$JMH_RESULT" <<'PY'
import json
import math
import statistics
import sys

def main():
    with open(sys.argv[1], encoding="utf-8") as handle:
        rows = json.load(handle)

    metrics = {}
    for row in rows:
        name = row["benchmark"].rsplit(".", 1)[-1]
        raw = [sample for fork in row["primaryMetric"]["rawData"] for sample in fork]
        metrics[name] = statistics.median(raw)

    if "candidate" not in metrics or "reference" not in metrics or metrics["reference"] <= 0:
        print("FAIL(performance-unavailable)")
        return 3

    slowdown = metrics["candidate"] / metrics["reference"]
    print(
        "METRIC "
        f"logical_names=4096 native_names=8192 "
        f"candidate_median_ms={metrics['candidate']:.6f} "
        f"reference_median_ms={metrics['reference']:.6f} "
        f"slowdown={slowdown:.3f} threshold=2.000"
    )
    if math.isfinite(slowdown) and slowdown < 2.0:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 2


try:
    status = main()
except BaseException as error:
    print(f"Performance result parsing failed: {error}", file=sys.stderr)
    print("FAIL(performance-unavailable)")
    status = 3
raise SystemExit(status)
PY
status=$?
if [ "$status" -eq 0 ]; then
  set_reward 1
  exit 0
fi
set_reward 0
exit 1
