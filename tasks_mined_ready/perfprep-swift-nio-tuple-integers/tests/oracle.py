#!/usr/bin/env python3
import os, re, subprocess
from pathlib import Path

ROOT = Path(os.environ.get("BENCHMARK_REPO", "/workspace/repo"))
RUNNER = ROOT / "Sources" / "BenchmarkVerifier"
PACKAGE = ROOT / "Package.swift"
FUNCTIONAL = 'import NIOCore\n\nfunc require(_ condition: @autoclosure () -> Bool, _ message: String) {\n    if !condition() { fatalError(message) }\n}\n\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 2)\n    let written = buffer.setMultipleIntegers(1, 2, at: 0, as: (UInt8, UInt8).self)\n    require(written == 2, "arity 2 byte count")\n    require(buffer.writerIndex == 0, "arity 2 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2], "arity 2 round trip")\n    require(buffer.readerIndex == 0, "arity 2 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 3)\n    let written = buffer.setMultipleIntegers(1, 2, 3, at: 0, as: (UInt8, UInt8, UInt8).self)\n    require(written == 3, "arity 3 byte count")\n    require(buffer.writerIndex == 0, "arity 3 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3], "arity 3 round trip")\n    require(buffer.readerIndex == 0, "arity 3 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 4)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, at: 0, as: (UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 4, "arity 4 byte count")\n    require(buffer.writerIndex == 0, "arity 4 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4], "arity 4 round trip")\n    require(buffer.readerIndex == 0, "arity 4 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 5)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 5, "arity 5 byte count")\n    require(buffer.writerIndex == 0, "arity 5 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5], "arity 5 round trip")\n    require(buffer.readerIndex == 0, "arity 5 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 6)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 6, "arity 6 byte count")\n    require(buffer.writerIndex == 0, "arity 6 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6], "arity 6 round trip")\n    require(buffer.readerIndex == 0, "arity 6 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 7)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 7, "arity 7 byte count")\n    require(buffer.writerIndex == 0, "arity 7 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7], "arity 7 round trip")\n    require(buffer.readerIndex == 0, "arity 7 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 8)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 8, "arity 8 byte count")\n    require(buffer.writerIndex == 0, "arity 8 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8], "arity 8 round trip")\n    require(buffer.readerIndex == 0, "arity 8 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 9)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 9, "arity 9 byte count")\n    require(buffer.writerIndex == 0, "arity 9 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9], "arity 9 round trip")\n    require(buffer.readerIndex == 0, "arity 9 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 10)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 10, "arity 10 byte count")\n    require(buffer.writerIndex == 0, "arity 10 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "arity 10 round trip")\n    require(buffer.readerIndex == 0, "arity 10 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 11)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 11, "arity 11 byte count")\n    require(buffer.writerIndex == 0, "arity 11 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], "arity 11 round trip")\n    require(buffer.readerIndex == 0, "arity 11 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 12)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 12, "arity 12 byte count")\n    require(buffer.writerIndex == 0, "arity 12 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], "arity 12 round trip")\n    require(buffer.readerIndex == 0, "arity 12 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 13)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 13, "arity 13 byte count")\n    require(buffer.writerIndex == 0, "arity 13 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], "arity 13 round trip")\n    require(buffer.readerIndex == 0, "arity 13 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 14)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 14, "arity 14 byte count")\n    require(buffer.writerIndex == 0, "arity 14 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14], "arity 14 round trip")\n    require(buffer.readerIndex == 0, "arity 14 get moved reader index")\n}\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 15)\n    let written = buffer.setMultipleIntegers(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\n    require(written == 15, "arity 15 byte count")\n    require(buffer.writerIndex == 0, "arity 15 set moved writer index")\n    buffer.moveWriterIndex(to: written)\n    var tuple = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)!\n    require(withUnsafeBytes(of: &tuple) { Array($0) } == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], "arity 15 round trip")\n    require(buffer.readerIndex == 0, "arity 15 get moved reader index")\n}\n\ndo {\n    let values: (UInt8, UInt16, UInt32, UInt64, UInt64, UInt32, UInt16, UInt8, UInt16, UInt32) =\n        (0x12, 0x3456, 0x789abcde, 0x0123456789abcdef, 0xfedcba9876543210, 0x13579bdf, 0x2468, 0xaa, 0xbbcc, 0xddeeff00)\n    for endianness in [Endianness.big, .little] {\n        var buffer = ByteBufferAllocator().buffer(capacity: 0)\n        buffer.writeRepeatingByte(0xee, count: 3)\n        let oldReader = buffer.readerIndex\n        let oldWriter = buffer.writerIndex\n        let count = buffer.setMultipleIntegers(values.0, values.1, values.2, values.3, values.4, values.5, values.6, values.7, values.8, values.9, at: oldWriter, endianness: endianness, as: (UInt8, UInt16, UInt32, UInt64, UInt64, UInt32, UInt16, UInt8, UInt16, UInt32).self)\n        require(count == 36, "mixed-width byte count")\n        require(buffer.readerIndex == oldReader && buffer.writerIndex == oldWriter, "set moved an index")\n        buffer.moveWriterIndex(to: oldWriter + count)\n        let result = buffer.getMultipleIntegers(at: oldWriter, endianness: endianness, as: (UInt8, UInt16, UInt32, UInt64, UInt64, UInt32, UInt16, UInt8, UInt16, UInt32).self)\n        require(result?.0 == values.0 && result?.1 == values.1 && result?.2 == values.2, "mixed-width prefix")\n        require(result?.3 == values.3 && result?.4 == values.4 && result?.5 == values.5, "mixed-width middle")\n        require(result?.6 == values.6 && result?.7 == values.7 && result?.8 == values.8 && result?.9 == values.9, "mixed-width suffix")\n        require(buffer.readerIndex == oldReader, "get moved reader index")\n    }\n}\n\ndo {\n    var buffer = ByteBufferAllocator().buffer(capacity: 16)\n    buffer.writeMultipleIntegers(UInt16(0x1122), UInt32(0x33445566), UInt8(0x77))\n    let tuple = buffer.getMultipleIntegers(at: 0, as: (UInt16, UInt32, UInt8).self)\n    require(tuple?.0 == 0x1122 && tuple?.1 == 0x33445566 && tuple?.2 == 0x77, "write/get compatibility")\n    require(buffer.getMultipleIntegers(at: 1, as: (UInt64, UInt8).self) == nil, "out-of-bounds get")\n    buffer.moveReaderIndex(forwardBy: 2)\n    require(buffer.getMultipleIntegers(at: 1, as: (UInt8, UInt8).self) == nil, "get before reader index")\n    require(buffer.getMultipleIntegers(at: 2, as: (UInt32, UInt8).self) != nil, "exact readable range")\n    let read = buffer.readMultipleIntegers(as: (UInt32, UInt8).self)\n    require(read?.0 == 0x33445566 && read?.1 == 0x77, "existing read compatibility")\n    require(buffer.readerIndex == 7, "existing read index movement")\n}\n\nprint("FUNCTIONAL_OK")\n'
METRIC = 'import NIOCore\n\nfunc require(_ condition: @autoclosure () -> Bool, _ message: String) {\n    if !condition() { fatalError(message) }\n}\n\nvar buffer = ByteBufferAllocator().buffer(capacity: 64)\nbuffer.writeRepeatingByte(7, count: 64)\n\n_benchmarkResetGetIntegerCalls()\nlet scalar: UInt8? = buffer.getInteger(at: 0)\nrequire(scalar == 7, "scalar control value")\nrequire(_benchmarkLoadGetIntegerCalls() == 1, "dead scalar counter")\n\n_benchmarkResetGetIntegerCalls()\nvar naiveValues: [UInt8] = []\nfor index in 0..<15 {\n    naiveValues.append(buffer.getInteger(at: index, as: UInt8.self)!)\n}\nrequire(naiveValues.count == 15, "naive control result")\nlet naive = _benchmarkLoadGetIntegerCalls()\n\n_benchmarkResetGetIntegerCalls()\nlet careful = buffer.withUnsafeReadableBytes { bytes in Array(bytes.prefix(15)) }.count == 15 ? 0 : -1\nrequire(careful == 0, "careful control result")\nrequire(_benchmarkLoadGetIntegerCalls() == 0, "careful control touched scalar API")\n\n_benchmarkResetGetIntegerCalls()\nlet candidate = buffer.getMultipleIntegers(at: 0, as: (UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8, UInt8).self)\nrequire(candidate != nil, "candidate metric call failed")\nlet candidateCalls = _benchmarkLoadGetIntegerCalls()\nprint("BENCHMARK_METRIC candidate=\\(candidateCalls) naive=\\(naive) careful=\\(careful)")\n'

class Correctness(Exception): pass

def run(command, timeout=600):
    try:
        completed = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise Correctness("verifier timeout") from exc
    if completed.returncode != 0:
        errors = [line for line in completed.stdout.splitlines() if "error:" in line or "fatal error:" in line]
        detail = " | ".join((errors or completed.stdout.splitlines()[-12:])[-12:])
        raise Correctness("command failed: " + detail[:1600])
    return completed.stdout

def install_runner(source):
    RUNNER.mkdir(parents=True, exist_ok=True)
    (RUNNER / "main.swift").write_text(source)

def instrument_get_integer():
    path = ROOT / "Sources" / "NIOCore" / "ByteBuffer-int.swift"
    original = path.read_text()
    if "_benchmarkGetIntegerCalls" in original:
        raise Correctness("counter instrumentation collision")
    marker = "extension ByteBuffer {"
    instrumentation = """import Atomics

@usableFromInline
internal let _benchmarkGetIntegerCalls = ManagedAtomic<Int>(0)

public func _benchmarkResetGetIntegerCalls() {
    _benchmarkGetIntegerCalls.store(0, ordering: .relaxed)
}

public func _benchmarkLoadGetIntegerCalls() -> Int {
    _benchmarkGetIntegerCalls.load(ordering: .relaxed)
}

"""
    if marker not in original:
        raise Correctness("unable to place counter instrumentation")
    changed = original.replace(marker, instrumentation + marker, 1)
    signature = "public func getInteger<T: FixedWidthInteger>("
    start = changed.find(signature)
    if start < 0:
        raise Correctness("public getInteger surface not found")
    body = changed.find(") -> T? {", start)
    if body < 0:
        raise Correctness("public getInteger body not found")
    insert = body + len(") -> T? {")
    changed = changed[:insert] + "\n        _benchmarkGetIntegerCalls.wrappingIncrement(ordering: .relaxed)" + changed[insert:]
    path.write_text(changed)
    return path, original

def main():
    package_original = PACKAGE.read_text()
    package_suffix = '\npackage.targets.append(.executableTarget(name: "BenchmarkVerifier", dependencies: ["NIOCore"]))\n'
    source_path = None
    source_original = None
    try:
        PACKAGE.write_text(package_original + package_suffix)
        install_runner(FUNCTIONAL)
        functional_output = run(["swift", "run", "--jobs", "2", "BenchmarkVerifier"])
        if not re.search(r"^FUNCTIONAL_OK$", functional_output, re.MULTILINE):
            raise Correctness("functional success marker missing")

        source_path, source_original = instrument_get_integer()
        install_runner(METRIC)
        output = run(["swift", "run", "--jobs", "2", "BenchmarkVerifier"])
    finally:
        PACKAGE.write_text(package_original)
        if source_path is not None and source_original is not None:
            source_path.write_text(source_original)

    matches = re.findall(r"^BENCHMARK_METRIC candidate=(\d+) naive=(\d+) careful=(\d+)$", output, re.MULTILINE)
    if len(matches) != 1:
        raise Correctness("metric output missing or ambiguous")
    candidate, naive, careful = map(int, matches[0])
    if naive != 15 or careful != 0:
        raise Correctness(f"counter controls invalid: naive={naive} careful={careful}")
    candidate_cost, naive_cost, careful_cost = candidate + 1, naive + 1, careful + 1
    threshold = 3
    if naive_cost / careful_cost < 5 or naive_cost / threshold < 5:
        raise Correctness("configured metric separation is below 5x")
    print(f"NOTE: scalar-get costs candidate={candidate_cost} naive={naive_cost} careful={careful_cost} threshold={threshold}")
    print("PASS(efficient)" if candidate_cost <= threshold else "FAIL(regressed)")

try:
    main()
except Correctness as exc:
    print("NOTE: " + str(exc).replace("\n", " "))
    print("FAIL(correctness)")
except Exception as exc:
    print("NOTE: verifier error: " + str(exc).replace("\n", " "))
    print("FAIL(correctness)")
