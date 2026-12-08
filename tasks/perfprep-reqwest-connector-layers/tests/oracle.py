#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATE = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("REQWEST_REPO_DIR", os.getcwd())).resolve()
BASELINE = Path(os.environ.get("REQWEST_BASELINE_DIR", "/opt/reqwest-baseline")).resolve()
REQUESTS = int(os.environ.get("ORACLE_REQUESTS", "5000"))
SAMPLES = int(os.environ.get("ORACLE_SAMPLES", "10"))

RUST_SOURCE = 'use futures_util::{stream, StreamExt};\nuse std::alloc::{GlobalAlloc, Layout, System};\nuse std::future::{pending, Future, Pending};\nuse std::pin::Pin;\nuse std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};\nuse std::sync::Arc;\nuse std::task::{Context, Poll};\nuse std::time::{Duration, Instant};\nuse tokio::io::{AsyncReadExt, AsyncWriteExt};\nuse tokio::net::TcpListener;\nuse tower::{Layer, Service};\n\nstruct CountingAllocator;\nstatic COUNTING: AtomicBool = AtomicBool::new(false);\nstatic ALLOCATIONS: AtomicUsize = AtomicUsize::new(0);\n\nunsafe impl GlobalAlloc for CountingAllocator {\n    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {\n        if COUNTING.load(Ordering::Relaxed) {\n            ALLOCATIONS.fetch_add(1, Ordering::Relaxed);\n        }\n        System.alloc(layout)\n    }\n\n    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {\n        if COUNTING.load(Ordering::Relaxed) {\n            ALLOCATIONS.fetch_add(1, Ordering::Relaxed);\n        }\n        System.alloc_zeroed(layout)\n    }\n\n    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {\n        if COUNTING.load(Ordering::Relaxed) {\n            ALLOCATIONS.fetch_add(1, Ordering::Relaxed);\n        }\n        System.realloc(ptr, layout, size)\n    }\n\n    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {\n        System.dealloc(ptr, layout)\n    }\n}\n\n#[global_allocator]\nstatic GLOBAL: CountingAllocator = CountingAllocator;\n\n#[derive(Clone)]\nstruct NeverLayer;\n\n#[derive(Clone)]\nstruct NeverService<S>(S);\n\nimpl<S> Layer<S> for NeverLayer {\n    type Service = NeverService<S>;\n\n    fn layer(&self, inner: S) -> Self::Service {\n        NeverService(inner)\n    }\n}\n\nimpl<S, Request> Service<Request> for NeverService<S>\nwhere\n    S: Service<Request>,\n    S::Response: Send + \'static,\n    S::Error: Send + \'static,\n{\n    type Response = S::Response;\n    type Error = S::Error;\n    type Future = Pending<Result<Self::Response, Self::Error>>;\n\n    fn poll_ready(&mut self, _cx: &mut Context<\'_>) -> Poll<Result<(), Self::Error>> {\n        Poll::Ready(Ok(()))\n    }\n\n    fn call(&mut self, _request: Request) -> Self::Future {\n        pending()\n    }\n}\n\n#[derive(Clone)]\nstruct TrackLayer {\n    active: Arc<AtomicUsize>,\n    maximum: Arc<AtomicUsize>,\n}\n\n#[derive(Clone)]\nstruct TrackService<S> {\n    inner: S,\n    active: Arc<AtomicUsize>,\n    maximum: Arc<AtomicUsize>,\n}\n\nimpl<S> Layer<S> for TrackLayer {\n    type Service = TrackService<S>;\n\n    fn layer(&self, inner: S) -> Self::Service {\n        TrackService {\n            inner,\n            active: self.active.clone(),\n            maximum: self.maximum.clone(),\n        }\n    }\n}\n\nstruct ActiveGuard(Arc<AtomicUsize>);\nimpl Drop for ActiveGuard {\n    fn drop(&mut self) {\n        self.0.fetch_sub(1, Ordering::SeqCst);\n    }\n}\n\nimpl<S, Request> Service<Request> for TrackService<S>\nwhere\n    S: Service<Request> + Send + \'static,\n    S::Future: Send + \'static,\n    S::Response: Send + \'static,\n    S::Error: Send + \'static,\n    Request: Send + \'static,\n{\n    type Response = S::Response;\n    type Error = S::Error;\n    type Future = Pin<Box<dyn Future<Output = Result<Self::Response, Self::Error>> + Send>>;\n\n    fn poll_ready(&mut self, cx: &mut Context<\'_>) -> Poll<Result<(), Self::Error>> {\n        self.inner.poll_ready(cx)\n    }\n\n    fn call(&mut self, request: Request) -> Self::Future {\n        let now = self.active.fetch_add(1, Ordering::SeqCst) + 1;\n        self.maximum.fetch_max(now, Ordering::SeqCst);\n        let guard = ActiveGuard(self.active.clone());\n        let future = self.inner.call(request);\n        Box::pin(async move {\n            tokio::time::sleep(Duration::from_millis(40)).await;\n            let result = future.await;\n            drop(guard);\n            result\n        })\n    }\n}\n\nasync fn serve() -> (String, tokio::task::JoinHandle<()>) {\n    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();\n    let address = listener.local_addr().unwrap();\n    let task = tokio::spawn(async move {\n        loop {\n            let (mut socket, _) = match listener.accept().await {\n                Ok(value) => value,\n                Err(_) => break,\n            };\n            tokio::spawn(async move {\n                let mut request = [0_u8; 2048];\n                let _ = socket.read(&mut request).await;\n                let _ = socket\n                    .write_all(b"HTTP/1.1 200 OK\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n")\n                    .await;\n                let _ = socket.shutdown().await;\n            });\n        }\n    });\n    (format!("http://{address}/"), task)\n}\n\nasync fn correctness() {\n    let (url, server) = serve().await;\n\n    let client = candidate_reqwest::Client::builder()\n        .pool_max_idle_per_host(0)\n        .connector_layer(tower::layer::util::Identity::new())\n        .build()\n        .unwrap();\n    let response = client.get(&url).send().await.unwrap();\n    assert!(response.status().is_success());\n    response.bytes().await.unwrap();\n\n    let timeout_client = candidate_reqwest::Client::builder()\n        .pool_max_idle_per_host(0)\n        .connect_timeout(Duration::from_millis(40))\n        .connector_layer(NeverLayer)\n        .build()\n        .unwrap();\n    let started = Instant::now();\n    let result = tokio::time::timeout(Duration::from_secs(1), timeout_client.get(&url).send())\n        .await\n        .expect("connect_timeout did not encompass the custom layer");\n    assert!(result.is_err(), "never-ready connector layer unexpectedly succeeded");\n    assert!(started.elapsed() < Duration::from_millis(900));\n\n    let active = Arc::new(AtomicUsize::new(0));\n    let maximum = Arc::new(AtomicUsize::new(0));\n    let track = TrackLayer {\n        active: active.clone(),\n        maximum: maximum.clone(),\n    };\n    let limited = candidate_reqwest::Client::builder()\n        .pool_max_idle_per_host(0)\n        .connector_layer(track)\n        .connector_layer(tower::limit::ConcurrencyLimitLayer::new(2))\n        .build()\n        .unwrap();\n    stream::iter(0..8)\n        .map(|_| {\n            let client = limited.clone();\n            let url = url.clone();\n            async move {\n                let response = client.get(url).send().await.unwrap();\n                response.bytes().await.unwrap();\n            }\n        })\n        .buffer_unordered(8)\n        .collect::<Vec<_>>()\n        .await;\n    assert_eq!(maximum.load(Ordering::SeqCst), 2, "later layers must wrap earlier layers");\n\n    blocking_correctness();\n    server.abort();\n    println!("CORRECTNESS PASS");\n}\n\nfn blocking_correctness() {\n    use std::io::{Read, Write};\n    use std::net::TcpListener as StdListener;\n\n    let listener = StdListener::bind("127.0.0.1:0").unwrap();\n    let address = listener.local_addr().unwrap();\n    let server = std::thread::spawn(move || {\n        let (mut socket, _) = listener.accept().unwrap();\n        let mut request = [0_u8; 2048];\n        let _ = socket.read(&mut request);\n        socket\n            .write_all(b"HTTP/1.1 200 OK\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n")\n            .unwrap();\n    });\n    let client = candidate_reqwest::blocking::Client::builder()\n        .connector_layer(tower::layer::util::Identity::new())\n        .build()\n        .unwrap();\n    let response = client.get(format!("http://{address}/")).send().unwrap();\n    assert!(response.status().is_success());\n    drop(response);\n    server.join().unwrap();\n}\n\nasync fn candidate_allocation_sample(identity: bool, requests: usize) -> usize {\n    let (url, server) = serve().await;\n    let builder = candidate_reqwest::Client::builder().pool_max_idle_per_host(0);\n    let client = if identity {\n        builder\n            .connector_layer(tower::layer::util::Identity::new())\n            .build()\n            .unwrap()\n    } else {\n        builder.build().unwrap()\n    };\n\n    for _ in 0..250 {\n        let response = client.get(&url).send().await.unwrap();\n        response.bytes().await.unwrap();\n    }\n\n    ALLOCATIONS.store(0, Ordering::SeqCst);\n    COUNTING.store(true, Ordering::SeqCst);\n    stream::iter(0..requests)\n        .map(|_| {\n            let client = client.clone();\n            let url = url.clone();\n            async move {\n                let response = client.get(url).send().await.unwrap();\n                response.bytes().await.unwrap();\n            }\n        })\n        .buffer_unordered(64)\n        .collect::<Vec<_>>()\n        .await;\n    COUNTING.store(false, Ordering::SeqCst);\n    let allocations = ALLOCATIONS.load(Ordering::SeqCst);\n    server.abort();\n    allocations\n}\n\nasync fn baseline_allocation_sample(requests: usize) -> usize {\n    let (url, server) = serve().await;\n    let client = baseline_reqwest::Client::builder()\n        .pool_max_idle_per_host(0)\n        .build()\n        .unwrap();\n\n    for _ in 0..250 {\n        let response = client.get(&url).send().await.unwrap();\n        response.bytes().await.unwrap();\n    }\n\n    ALLOCATIONS.store(0, Ordering::SeqCst);\n    COUNTING.store(true, Ordering::SeqCst);\n    stream::iter(0..requests)\n        .map(|_| {\n            let client = client.clone();\n            let url = url.clone();\n            async move {\n                let response = client.get(url).send().await.unwrap();\n                response.bytes().await.unwrap();\n            }\n        })\n        .buffer_unordered(64)\n        .collect::<Vec<_>>()\n        .await;\n    COUNTING.store(false, Ordering::SeqCst);\n    let allocations = ALLOCATIONS.load(Ordering::SeqCst);\n    server.abort();\n    allocations\n}\n\nfn median(values: &mut [usize]) -> usize {\n    values.sort_unstable();\n    values[values.len() / 2]\n}\n\n#[tokio::main(flavor = "current_thread")]\nasync fn main() {\n    let mode = std::env::args().nth(1).unwrap_or_else(|| "all".to_string());\n    if mode == "correctness" || mode == "all" {\n        correctness().await;\n    }\n    if mode == "alloc" || mode == "all" {\n        let requests = std::env::var("ORACLE_REQUESTS")\n            .ok()\n            .and_then(|value| value.parse().ok())\n            .unwrap_or(10_000);\n        let samples = std::env::var("ORACLE_SAMPLES")\n            .ok()\n            .and_then(|value| value.parse().ok())\n            .unwrap_or(10);\n        let mut baseline = Vec::with_capacity(samples);\n        let mut candidate = Vec::with_capacity(samples);\n        let mut identity = Vec::with_capacity(samples);\n        for _ in 0..samples {\n            baseline.push(baseline_allocation_sample(requests).await);\n            candidate.push(candidate_allocation_sample(false, requests).await);\n            identity.push(candidate_allocation_sample(true, requests).await);\n        }\n        let baseline = median(&mut baseline);\n        let candidate = median(&mut candidate);\n        let identity = median(&mut identity);\n        let overhead = candidate as isize - baseline as isize;\n        println!("METRIC samples={samples} requests_per_sample={requests} baseline_no_layer_allocs={baseline} candidate_no_layer_allocs={candidate} identity_allocs={identity} overhead={overhead}");\n    }\n}\n'

def toml_path(path: Path) -> str:
    return str(path).replace("\\", "\\\\").replace('"', '\\"')


def run(command, cwd, env):
    return subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def show(result):
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)


def main():
    if not (CANDIDATE / "Cargo.toml").is_file() or not (BASELINE / "Cargo.toml").is_file():
        print("missing candidate or preserved baseline", file=sys.stderr)
        print("FAIL(correctness)")
        return 1

    work = Path(tempfile.mkdtemp(prefix="reqwest-connector-oracle-"))
    try:
        (work / "src").mkdir()
        cargo_toml = f'''[package]
name = "reqwest-connector-layer-oracle"
version = "0.1.0"
edition = "2021"

[dependencies]
candidate_reqwest = {{ package = "reqwest", path = "{toml_path(CANDIDATE)}", default-features = false, features = ["blocking"] }}
baseline_reqwest = {{ package = "reqwest-baseline", path = "{toml_path(BASELINE)}", default-features = false }}
tokio = {{ version = "1", features = ["macros", "rt", "net", "io-util", "time", "sync"] }}
tower = {{ version = "=0.5.2", features = ["util", "timeout", "limit"] }}
futures-util = "0.3"
'''
        (work / "Cargo.toml").write_text(cargo_toml)
        (work / "src" / "main.rs").write_text(RUST_SOURCE)

        env = os.environ.copy()
        env.update({"CARGO_NET_OFFLINE": "true", "ORACLE_REQUESTS": str(REQUESTS), "ORACLE_SAMPLES": str(SAMPLES)})
        command = ["cargo", "run", "--offline", "--release", "--quiet", "--"]

        correctness = run(command + ["correctness"], work, env)
        show(correctness)
        if correctness.returncode != 0 or "CORRECTNESS PASS" not in correctness.stdout:
            print("FAIL(correctness)")
            return 1

        performance = run(command + ["alloc"], work, env)
        show(performance)
        if performance.returncode != 0:
            print("FAIL(measurement)")
            return 1

        match = re.search(
            r"METRIC samples=(\d+) requests_per_sample=(\d+) baseline_no_layer_allocs=(\d+) "
            r"candidate_no_layer_allocs=(\d+) identity_allocs=(\d+) overhead=(-?\d+)",
            performance.stdout,
        )
        if not match:
            print("FAIL(measurement)")
            return 1

        samples, requests, baseline, candidate, identity, overhead = map(int, match.groups())
        threshold = max(250, requests // 4)
        print(
            f"ALLOCATION_GATE samples={samples} requests_per_sample={requests} "
            f"baseline={baseline} candidate={candidate} identity={identity} "
            f"overhead={overhead} allowed_overhead={threshold}"
        )
        if overhead <= threshold:
            print("PASS(efficient)")
            return 0
        print("FAIL(regressed)")
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
