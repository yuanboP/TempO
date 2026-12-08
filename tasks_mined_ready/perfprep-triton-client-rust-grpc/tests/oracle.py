#!/usr/bin/env python3
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
CANDIDATE = pathlib.Path("/workspace/client/src/rust/triton-client")

CARGO_TOML = r'''[package]
name = "triton-client-verifier"
version = "0.1.0"
edition = "2021"
build = "build.rs"

[dependencies]
prost = "0.13"
tokio = { version = "1", features = ["rt-multi-thread", "macros", "net", "time"] }
tokio-stream = { version = "0.1", features = ["net"] }
tonic = "0.12"
triton-client = { path = "/workspace/client/src/rust/triton-client" }

[build-dependencies]
tonic-build = "0.12"
'''

BUILD_RS = r'''fn main() -> Result<(), Box<dyn std::error::Error>> {
    tonic_build::configure().build_client(true).build_server(true)
        .compile_protos(&["proto/verifier.proto"], &["proto"])?;
    Ok(())
}
'''

PROTO = r'''syntax = "proto3";
package inference;

service GRPCInferenceService {
  rpc ServerLive(ServerLiveRequest) returns (ServerLiveResponse);
  rpc ModelConfig(ModelConfigRequest) returns (ModelConfigResponse);
  rpc ModelInfer(ModelInferRequest) returns (ModelInferResponse);
}
message ServerLiveRequest {}
message ServerLiveResponse { bool live = 1; }
message ModelConfigRequest { string name = 1; string version = 2; }
message ModelConfigResponse { ModelConfig config = 1; }
message ModelConfig { string name = 1; string platform = 2; string backend = 17; }
message ModelInferRequest {
  string model_name = 1;
  string model_version = 2;
  string id = 3;
}
message ModelInferResponse {
  string model_name = 1;
  string model_version = 2;
  string id = 3;
}
'''

MAIN_RS = r'''use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};
use std::time::Duration;
use tokio::net::TcpListener;
use tokio_stream::{StreamExt, wrappers::TcpListenerStream};
use tonic::{Request, Response, Status};
use tonic::transport::{Channel, Endpoint, Server};
use triton_client::TritonClient;
use triton_client::generated::inference as candidate;

pub mod wire { tonic::include_proto!("inference"); }
use wire::grpc_inference_service_client::GrpcInferenceServiceClient;
use wire::grpc_inference_service_server::{GrpcInferenceService, GrpcInferenceServiceServer};

const ROUNDS: usize = 15;

#[derive(Clone, Default)]
struct Counts {
    live: Arc<AtomicUsize>,
    config: Arc<AtomicUsize>,
    infer: Arc<AtomicUsize>,
}

#[derive(Clone)]
struct TestService { counts: Counts }

#[tonic::async_trait]
impl GrpcInferenceService for TestService {
    async fn server_live(&self, _request: Request<wire::ServerLiveRequest>)
        -> Result<Response<wire::ServerLiveResponse>, Status> {
        self.counts.live.fetch_add(1, Ordering::SeqCst);
        Ok(Response::new(wire::ServerLiveResponse { live: true }))
    }

    async fn model_config(&self, request: Request<wire::ModelConfigRequest>)
        -> Result<Response<wire::ModelConfigResponse>, Status> {
        let request = request.into_inner();
        if request.name != "demo" || request.version != "1" {
            return Err(Status::invalid_argument("unexpected model selection"));
        }
        self.counts.config.fetch_add(1, Ordering::SeqCst);
        Ok(Response::new(wire::ModelConfigResponse {
            config: Some(wire::ModelConfig {
                name: "demo".into(), platform: "test".into(), backend: "test".into()
            }),
        }))
    }

    async fn model_infer(&self, request: Request<wire::ModelInferRequest>)
        -> Result<Response<wire::ModelInferResponse>, Status> {
        let request = request.into_inner();
        if request.model_name != "demo" || request.model_version != "1" || request.id != "request-7" {
            return Err(Status::invalid_argument("unexpected inference request"));
        }
        self.counts.infer.fetch_add(1, Ordering::SeqCst);
        Ok(Response::new(wire::ModelInferResponse {
            model_name: request.model_name,
            model_version: request.model_version,
            id: request.id,
        }))
    }
}

struct RunningServer {
    url: String,
    connections: Arc<AtomicUsize>,
    counts: Counts,
    task: tokio::task::JoinHandle<()>,
}

async fn start_server() -> Result<RunningServer, Box<dyn std::error::Error>> {
    let listener = TcpListener::bind("127.0.0.1:0").await?;
    let address = listener.local_addr()?;
    let connections = Arc::new(AtomicUsize::new(0));
    let seen = connections.clone();
    let incoming = TcpListenerStream::new(listener).map(move |accepted| {
        if accepted.is_ok() { seen.fetch_add(1, Ordering::SeqCst); }
        accepted
    });
    let counts = Counts::default();
    let service = TestService { counts: counts.clone() };
    let task = tokio::spawn(async move {
        let _ = Server::builder()
            .add_service(GrpcInferenceServiceServer::new(service))
            .serve_with_incoming(incoming)
            .await;
    });
    Ok(RunningServer {
        url: format!("http://{address}"), connections, counts, task
    })
}

fn assert_counts(counts: &Counts) -> Result<(), String> {
    let actual = (
        counts.live.load(Ordering::SeqCst),
        counts.config.load(Ordering::SeqCst),
        counts.infer.load(Ordering::SeqCst),
    );
    if actual != (ROUNDS, ROUNDS, ROUNDS) {
        return Err(format!("functional call counts were {:?}", actual));
    }
    Ok(())
}

async fn control_call(client: &mut GrpcInferenceServiceClient<Channel>, kind: usize)
    -> Result<(), Box<dyn std::error::Error>> {
    match kind {
        0 => { if !client.server_live(wire::ServerLiveRequest {}).await?.into_inner().live { return Err("live=false".into()); } }
        1 => {
            let response = client.model_config(wire::ModelConfigRequest { name: "demo".into(), version: "1".into() }).await?.into_inner();
            if response.config.map(|c| c.name) != Some("demo".into()) { return Err("bad config".into()); }
        }
        _ => {
            let response = client.model_infer(wire::ModelInferRequest { model_name: "demo".into(), model_version: "1".into(), id: "request-7".into() }).await?.into_inner();
            if response.model_name != "demo" || response.id != "request-7" { return Err("bad inference response".into()); }
        }
    }
    Ok(())
}

async fn careful_control() -> Result<usize, Box<dyn std::error::Error>> {
    let server = start_server().await?;
    let channel = Endpoint::from_shared(server.url.clone())?.connect().await?;
    let mut client = GrpcInferenceServiceClient::new(channel);
    for _ in 0..ROUNDS { for kind in 0..3 { control_call(&mut client, kind).await?; } }
    tokio::time::sleep(Duration::from_millis(100)).await;
    assert_counts(&server.counts)?;
    let metric = server.connections.load(Ordering::SeqCst);
    server.task.abort();
    Ok(metric)
}

async fn naive_control() -> Result<usize, Box<dyn std::error::Error>> {
    let server = start_server().await?;
    for _ in 0..ROUNDS {
        for kind in 0..3 {
            let channel = Endpoint::from_shared(server.url.clone())?.connect().await?;
            let mut client = GrpcInferenceServiceClient::new(channel);
            control_call(&mut client, kind).await?;
        }
    }
    tokio::time::sleep(Duration::from_millis(100)).await;
    assert_counts(&server.counts)?;
    let metric = server.connections.load(Ordering::SeqCst);
    server.task.abort();
    Ok(metric)
}

async fn candidate_run() -> Result<usize, Box<dyn std::error::Error>> {
    let server = start_server().await?;
    let client = TritonClient::connect(&server.url).await?;
    for _ in 0..ROUNDS {
        if !client.is_server_live().await? { return Err("is_server_live returned false".into()); }
        let config = client.model_config("demo", "1").await?;
        if config.name != "demo" || config.platform != "test" { return Err("model_config returned wrong data".into()); }
        let request = candidate::ModelInferRequest {
            model_name: "demo".into(), model_version: "1".into(), id: "request-7".into(), ..Default::default()
        };
        let response = client.infer(request).await?;
        if response.model_name() != "demo" || response.model_version() != "1" || response.id() != "request-7" {
            return Err("infer returned wrong data".into());
        }
    }
    tokio::time::sleep(Duration::from_millis(100)).await;
    assert_counts(&server.counts)?;
    let metric = server.connections.load(Ordering::SeqCst);
    server.task.abort();
    Ok(metric)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let careful = careful_control().await?;
    let naive = naive_control().await?;
    if careful != 1 || naive < 25 || naive < careful * 25 {
        return Err(format!("connection counter control failed: careful={careful}, naive={naive}").into());
    }
    let candidate = candidate_run().await?;
    println!("{{\"careful_control\":{careful},\"naive_control\":{naive},\"candidate\":{candidate}}}");
    Ok(())
}
'''


def emit(verdict: str, note: str | None = None) -> None:
    if verdict not in VERDICTS:
        verdict = "FAIL(correctness)"
        note = "verifier attempted to emit a non-canonical verdict"
    if note:
        print(f"note: {note}", file=sys.stderr)
    print(verdict)


def main() -> None:
    if not CANDIDATE.is_dir():
        emit("FAIL(correctness)", "Rust crate directory is missing")
        return
    root = pathlib.Path(tempfile.mkdtemp(prefix="triton-verifier-"))
    try:
        (root / "src").mkdir()
        (root / "proto").mkdir()
        (root / "Cargo.toml").write_text(CARGO_TOML)
        (root / "build.rs").write_text(BUILD_RS)
        (root / "proto/verifier.proto").write_text(PROTO)
        (root / "src/main.rs").write_text(MAIN_RS)
        env = os.environ.copy()
        env["CARGO_NET_OFFLINE"] = "true"
        result = subprocess.run(
            ["cargo", "run", "--quiet", "--release"], cwd=root, env=env,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=780,
        )
        if result.returncode != 0:
            stderr_lines = result.stderr.strip().splitlines()
            note = " | ".join(stderr_lines[-30:]) if stderr_lines else "build or functional run failed"
            emit("FAIL(correctness)", note)
            return
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        if len(lines) != 1:
            emit("FAIL(correctness)", "verifier harness emitted unexpected output")
            return
        metrics = json.loads(lines[0])
        careful = int(metrics["careful_control"])
        naive = int(metrics["naive_control"])
        candidate = int(metrics["candidate"])
        if os.environ.get("ORACLE_REPORT_METRICS"):
            print(f"note: metrics careful_control={careful} naive_control={naive} candidate={candidate}", file=sys.stderr)
        if careful != 1 or naive < 25 or naive < careful * 25:
            emit("FAIL(correctness)", f"dead or weak instrument: careful={careful}, naive={naive}")
        elif candidate <= 5:
            emit("PASS(efficient)", f"connections={candidate}, naive_control={naive}, careful_control={careful}, efficient_limit=5")
        else:
            emit("FAIL(regressed)", f"connections={candidate}, naive_control={naive}, careful_control={careful}, efficient_limit=5")
    except subprocess.TimeoutExpired:
        emit("FAIL(correctness)", "verifier build or run timed out")
    except Exception as exc:
        emit("FAIL(correctness)", f"verifier error: {type(exc).__name__}: {exc}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
