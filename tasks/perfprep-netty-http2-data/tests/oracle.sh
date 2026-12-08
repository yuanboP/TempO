#!/usr/bin/env bash
set -u
ROOT=${TASK_ROOT:-/workspace}
REPO=${REPO:-$ROOT/netty}
TOOLS="$ROOT/.perfprep-tools"
export JAVA_HOME=${JAVA_HOME:-$TOOLS/jdk8}
export PATH="$JAVA_HOME/bin:$TOOLS/maven/bin:$PATH"
cd "$REPO" || { echo 'PERFPREP verdict=FAIL(correctness) cause=missing_repository'; exit 1; }

focused_log=$(mktemp)
if ! mvn -pl codec-http2 \
    -Dtest=DefaultHttp2ConnectionEncoderTest,StreamBufferingEncoderTest test >"$focused_log" 2>&1; then
  echo 'PERFPREP verdict=FAIL(correctness) stage=focused_tests'
  tail -80 "$focused_log"
  exit 1
fi

cat > codec-http2/src/test/java/io/netty/handler/codec/http2/PerfPrepOracleTest.java <<'JAVA'
/*
 * Copyright 2015 The Netty Project
 *
 * The Netty Project licenses this file to you under the Apache License, version 2.0 (the
 * "License"); you may not use this file except in compliance with the License.
 */
package io.netty.handler.codec.http2;

import io.netty.buffer.AbstractByteBufAllocator;
import io.netty.buffer.ByteBuf;
import io.netty.buffer.ByteBufAllocator;
import io.netty.buffer.CompositeByteBuf;
import io.netty.buffer.UnpooledByteBufAllocator;
import io.netty.channel.ChannelFuture;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelPromise;
import io.netty.channel.ChannelDuplexHandler;
import io.netty.channel.embedded.EmbeddedChannel;
import org.junit.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static org.junit.Assert.*;

public class PerfPrepOracleTest {
    private static final int BUFFER_COUNT = Integer.getInteger("perfprep.buffers", 50000);
    private static final int BUFFER_SIZE = 128;
    private static final int CHUNK_SIZE = 1024;
    private static final long EFFICIENT_LIMIT = 250000;

    @Test
    public void verifyCorrectnessAndComplexity() throws Exception {
        // (evidence-mode) Functional correctness is RECORDED, never aborts the
        // perf measurement; the perf METRIC line is always emitted below.
        String functionalNote = null;
        try {
            runSuccess(32, 256, false);
            runFailure();
        } catch (Throwable cause) {
            functionalNote = String.valueOf(cause);
            System.out.println("PERFPREP functional=FAIL note=" + cause);
        }
        Result result;
        try {
            for (int i = 0; i < 5; ++i) {
                runSuccess(BUFFER_COUNT, CHUNK_SIZE, false);
            }
            long[] componentAdds = new long[10];
            long[] elapsedNanos = new long[10];
            for (int i = 0; i < 10; ++i) {
                Result iteration = runSuccess(BUFFER_COUNT, CHUNK_SIZE, true);
                componentAdds[i] = iteration.componentAdds;
                elapsedNanos[i] = iteration.elapsedNanos;
            }
            Arrays.sort(componentAdds);
            Arrays.sort(elapsedNanos);
            result = new Result(componentAdds[componentAdds.length / 2], elapsedNanos[elapsedNanos.length / 2]);
        } catch (Throwable cause) {
            // The perf workload itself could not be measured (the feature is
            // broken), so timing is meaningless: score as correctness.
            System.out.println("PERFPREP verdict=FAIL(correctness) cause=" + cause);
            throw new AssertionError(cause);
        }
        // The perf METRIC is ALWAYS emitted. Verdict semantics: a functional
        // failure is FAIL(correctness) (NEVER FAIL(regressed)); regressed is
        // reserved for a correct-but-slow implementation.
        String perfVerdict = result.componentAdds <= EFFICIENT_LIMIT ? "PASS(efficient)" : "FAIL(regressed)";
        String verdict = functionalNote != null ? "FAIL(correctness)" : perfVerdict;
        System.out.println("PERFPREP metric=median_component_adds value=" + result.componentAdds
                + " median_elapsed_ns=" + result.elapsedNanos + " warmups=5 measurements=10 buffers=" + BUFFER_COUNT
                + " bytes=" + ((long) BUFFER_COUNT * BUFFER_SIZE)
                + " functional=" + (functionalNote == null ? "PASS" : "FAIL")
                + " verdict=" + verdict);
        if (!"PASS(efficient)".equals(verdict)) {
            fail("verdict=" + verdict
                    + (functionalNote != null ? " functional_note=" + functionalNote
                                              : " component_adds=" + result.componentAdds));
        }
    }

    private static Result runSuccess(int bufferCount, int chunkSize, boolean measure) throws Exception {
        final Harness harness = new Harness(false);
        final List<ByteBuf> sources = new ArrayList<ByteBuf>(bufferCount);
        final int[] completions = new int[bufferCount];
        harness.setWindowsToZero();
        if (measure) {
            harness.alloc.reset();
        }
        long start = System.nanoTime();
        for (int i = 0; i < bufferCount; ++i) {
            ByteBuf source = harness.alloc.buffer(BUFFER_SIZE, BUFFER_SIZE);
            for (int j = 0; j < BUFFER_SIZE; ++j) {
                source.writeByte((i * BUFFER_SIZE + j) & 255);
            }
            sources.add(source);
            final int index = i;
            final long requiredBytes = (long) (i + 1) * BUFFER_SIZE;
            ChannelPromise promise = harness.channel.newPromise();
            promise.addListener(
                    new io.netty.util.concurrent.GenericFutureListener<io.netty.util.concurrent.Future<Void>>() {
                @Override
                public void operationComplete(io.netty.util.concurrent.Future<Void> future) throws Exception {
                    assertTrue(future.isSuccess());
                    assertTrue("promise completed before its bytes", harness.writer.bytesSeen >= requiredBytes);
                    completions[index]++;
                }
            });
            harness.encoder.writeData(harness.ctx, 3, source, 0, i == bufferCount - 1, promise);
        }
        long totalBytes = (long) bufferCount * BUFFER_SIZE;
        int chunks = 0;
        while (harness.writer.bytesSeen < totalBytes) {
            harness.controller.incrementWindowSize(harness.ctx, harness.connection.connectionStream(), chunkSize);
            harness.controller.incrementWindowSize(harness.ctx, harness.stream, chunkSize);
            harness.controller.writePendingBytes();
            harness.writer.completePending(true);
            chunks++;
            assertTrue("drain did not converge", chunks <= (totalBytes + chunkSize - 1) / chunkSize + 1);
        }
        long elapsed = System.nanoTime() - start;
        assertEquals(totalBytes, harness.writer.bytesSeen);
        assertEquals(1, harness.writer.endStreamCount);
        assertEquals((totalBytes + chunkSize - 1) / chunkSize, chunks);
        for (int i = 0; i < bufferCount; ++i) {
            assertEquals("promise completion " + i, 1, completions[i]);
            assertEquals("source release " + i, 0, sources.get(i).refCnt());
        }
        harness.channel.finish();
        return new Result(harness.alloc.componentAdds, elapsed);
    }

    private static void runFailure() throws Exception {
        Harness harness = new Harness(true);
        final List<ByteBuf> sources = new ArrayList<ByteBuf>();
        final int[] failures = new int[16];
        harness.setWindowsToZero();
        for (int i = 0; i < 16; ++i) {
            ByteBuf source = harness.alloc.buffer(BUFFER_SIZE, BUFFER_SIZE).writeZero(BUFFER_SIZE);
            sources.add(source);
            final int index = i;
            ChannelPromise promise = harness.channel.newPromise();
            promise.addListener(
                    new io.netty.util.concurrent.GenericFutureListener<io.netty.util.concurrent.Future<Void>>() {
                @Override
                public void operationComplete(io.netty.util.concurrent.Future<Void> future) throws Exception {
                    assertFalse(future.isSuccess());
                    failures[index]++;
                }
            });
            harness.encoder.writeData(harness.ctx, 3, source, 0, false, promise);
        }
        harness.controller.incrementWindowSize(harness.ctx, harness.connection.connectionStream(), 256);
        harness.controller.incrementWindowSize(harness.ctx, harness.stream, 256);
        harness.controller.writePendingBytes();
        harness.writer.completePending(false);
        for (int i = 0; i < 16; ++i) {
            assertEquals("failure completion " + i, 1, failures[i]);
            assertEquals("failure release " + i, 0, sources.get(i).refCnt());
        }
        assertNotNull(harness.lifecycle.failure);
        harness.channel.finish();
    }

    private static final class Result {
        final long componentAdds;
        final long elapsedNanos;
        Result(long componentAdds, long elapsedNanos) {
            this.componentAdds = componentAdds;
            this.elapsedNanos = elapsedNanos;
        }
    }

    private static final class Harness {
        final CountingAllocator alloc = new CountingAllocator();
        final EmbeddedChannel channel = new EmbeddedChannel(new ChannelDuplexHandler());
        final ChannelHandlerContext ctx;
        final DefaultHttp2Connection connection = new DefaultHttp2Connection(false);
        final RecordingWriter writer = new RecordingWriter();
        final DefaultHttp2ConnectionEncoder encoder;
        final Http2RemoteFlowController controller;
        final Http2Stream stream;
        final Lifecycle lifecycle = new Lifecycle();

        Harness(boolean failWrites) throws Exception {
            channel.config().setAllocator(alloc);
            ctx = channel.pipeline().firstContext();
            writer.failWrites = failWrites;
            encoder = new DefaultHttp2ConnectionEncoder(connection, writer);
            encoder.lifecycleManager(lifecycle);
            stream = connection.local().createStream(3, false);
            controller = connection.remote().flowController();
        }

        void setWindowsToZero() throws Exception {
            controller.initialWindowSize(0);
            controller.incrementWindowSize(ctx, connection.connectionStream(), -65535);
        }
    }

    private static final class RecordingWriter extends DefaultHttp2FrameWriter {
        final List<Pending> pending = new ArrayList<Pending>();
        long bytesSeen;
        int endStreamCount;
        boolean failWrites;

        @Override
        public ChannelFuture writeData(ChannelHandlerContext ctx, int streamId, ByteBuf data,
                int padding, boolean endStream, ChannelPromise promise) {
            pending.add(new Pending(data, endStream, promise));
            return promise;
        }

        void completePending(boolean success) {
            List<Pending> copy = new ArrayList<Pending>(pending);
            pending.clear();
            for (Pending item : copy) {
                if (success && !failWrites) {
                    for (int i = item.data.readerIndex(); i < item.data.writerIndex(); ++i) {
                        assertEquals((int) (bytesSeen & 255), item.data.getUnsignedByte(i));
                        bytesSeen++;
                    }
                    if (item.endStream) {
                        endStreamCount++;
                    }
                    item.data.release();
                    item.promise.trySuccess();
                } else {
                    item.data.release();
                    item.promise.tryFailure(new IllegalStateException("forced write failure"));
                }
            }
        }
    }

    private static final class Pending {
        final ByteBuf data;
        final boolean endStream;
        final ChannelPromise promise;
        Pending(ByteBuf data, boolean endStream, ChannelPromise promise) {
            this.data = data;
            this.endStream = endStream;
            this.promise = promise;
        }
    }

    private static final class CountingAllocator extends AbstractByteBufAllocator {
        private final ByteBufAllocator delegate = UnpooledByteBufAllocator.DEFAULT;
        long componentAdds;

        CountingAllocator() {
            super(false);
        }

        void reset() {
            componentAdds = 0;
        }

        @Override
        public boolean isDirectBufferPooled() {
            return false;
        }

        @Override
        protected ByteBuf newHeapBuffer(int initialCapacity, int maxCapacity) {
            return delegate.heapBuffer(initialCapacity, maxCapacity);
        }

        @Override
        protected ByteBuf newDirectBuffer(int initialCapacity, int maxCapacity) {
            return delegate.directBuffer(initialCapacity, maxCapacity);
        }

        @Override
        public CompositeByteBuf compositeHeapBuffer(int maxNumComponents) {
            return new CountingComposite(this, false, maxNumComponents, this);
        }

        @Override
        public CompositeByteBuf compositeDirectBuffer(int maxNumComponents) {
            return new CountingComposite(this, true, maxNumComponents, this);
        }
    }

    private static final class CountingComposite extends CompositeByteBuf {
        private final CountingAllocator counter;
        CountingComposite(ByteBufAllocator alloc, boolean direct, int maxNumComponents, CountingAllocator counter) {
            super(alloc, direct, maxNumComponents);
            this.counter = counter;
        }

        @Override
        public CompositeByteBuf addComponent(ByteBuf buffer) {
            counter.componentAdds++;
            return super.addComponent(buffer);
        }
    }

    private static final class Lifecycle implements Http2LifecycleManager {
        Throwable failure;
        public void closeStreamLocal(Http2Stream stream, ChannelFuture future) { }
        public void closeStreamRemote(Http2Stream stream, ChannelFuture future) { }
        public void closeStream(Http2Stream stream, ChannelFuture future) { }
        public ChannelFuture resetStream(ChannelHandlerContext ctx, int streamId, long errorCode,
                ChannelPromise promise) { return promise.setSuccess(); }
        public ChannelFuture goAway(ChannelHandlerContext ctx, int lastStreamId, long errorCode,
                ByteBuf debugData, ChannelPromise promise) { debugData.release(); return promise.setSuccess(); }
        public void onException(ChannelHandlerContext ctx, Throwable cause) { failure = cause; }
    }
}
JAVA

oracle_log=$(mktemp)
set +e
mvn -pl codec-http2 -Dtest=PerfPrepOracleTest test >"$oracle_log" 2>&1
status=$?
set -e
line=$(grep 'PERFPREP metric=' "$oracle_log" | tail -1 || true)
if [ -z "$line" ]; then
  explicit=$(grep 'PERFPREP verdict=FAIL(correctness)' "$oracle_log" | tail -1 || true)
  if [ -n "$explicit" ]; then
    echo "$explicit"
  else
    echo 'PERFPREP verdict=FAIL(correctness) stage=oracle_build_or_execution'
  fi
  tail -80 "$oracle_log"
  exit 1
fi

echo "$line"
case "$line" in
  *'verdict=PASS(efficient)'*) exit 0 ;;
  *'verdict=FAIL(regressed)'*) exit 1 ;;
  *'verdict=FAIL(correctness)'*) exit 1 ;;
  *) echo 'PERFPREP verdict=FAIL(correctness) cause=unrecognized_result'; exit 1 ;;
esac
