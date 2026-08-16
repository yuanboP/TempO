#!/usr/bin/env python3
import os, pathlib, shutil, socket, ssl, subprocess, sys, tempfile, threading, time

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
TEST_DIR = pathlib.Path(__file__).resolve().parent

SPY_SOURCE = r"""#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <netdb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>

typedef int (*real_gai_t)(const char *, const char *, const struct addrinfo *, struct addrinfo **);
typedef void (*real_free_t)(struct addrinfo *);

int getaddrinfo(const char *node, const char *service, const struct addrinfo *hints, struct addrinfo **result) {
    if (!node || strcmp(node, "benchmark.invalid") != 0) {
        real_gai_t real_gai = (real_gai_t)dlsym(RTLD_NEXT, "getaddrinfo");
        return real_gai(node, service, hints, result);
    }
    const char *log_path = getenv("DNS_SPY_LOG");
    if (log_path) { FILE *file = fopen(log_path, "a"); if (file) { fputs("1\n", file); fclose(file); } }
    int port = service ? atoi(service) : 0;
    struct addrinfo *first = calloc(1, sizeof(*first));
    struct addrinfo *second = calloc(1, sizeof(*second));
    struct sockaddr_in *a = calloc(1, sizeof(*a));
    struct sockaddr_in *b = calloc(1, sizeof(*b));
    if (!first || !second || !a || !b) return EAI_MEMORY;
    a->sin_family = AF_INET; a->sin_port = htons((uint16_t)port); inet_pton(AF_INET, "127.0.0.1", &a->sin_addr);
    b->sin_family = AF_INET; b->sin_port = htons((uint16_t)port); inet_pton(AF_INET, "127.0.0.2", &b->sin_addr);
    first->ai_family = second->ai_family = AF_INET;
    first->ai_socktype = second->ai_socktype = SOCK_STREAM;
    first->ai_protocol = second->ai_protocol = IPPROTO_TCP;
    first->ai_addrlen = second->ai_addrlen = sizeof(struct sockaddr_in);
    first->ai_addr = (struct sockaddr *)a; second->ai_addr = (struct sockaddr *)b;
    first->ai_next = second; *result = first; return 0;
}

void freeaddrinfo(struct addrinfo *result) {
    if (result && result->ai_addr && (result->ai_addr->sa_family == AF_INET)) {
        while (result) { struct addrinfo *next = result->ai_next; free(result->ai_addr); free(result); result = next; }
        return;
    }
    real_free_t real_free = (real_free_t)dlsym(RTLD_NEXT, "freeaddrinfo"); real_free(result);
}
"""
VERIFIER_SOURCE = r"""import AsyncHTTPClient
import NIOCore
import NIOHTTP1
import NIOPosix
import NIOSSL

@main struct HarborVerifier {
    static func main() async throws {
        let arguments = CommandLine.arguments
        guard arguments.count == 5, let port = Int(arguments[3]), let count = Int(arguments[4]) else { throw VerifierError.arguments }
        let scheme = arguments[2]
        var configuration = HTTPClient.Configuration()
        configuration.dnsResolver = .randomized
        configuration.httpVersion = .http1Only
        if scheme == "https" {
            configuration.tlsConfiguration = .clientDefault
            configuration.tlsConfiguration?.certificateVerification = .none
        }
        let group = MultiThreadedEventLoopGroup(numberOfThreads: 1)
        let client = HTTPClient(eventLoopGroupProvider: .shared(group), configuration: configuration)
        for _ in 0..<count {
            let request = HTTPClientRequest(url: "\(scheme)://benchmark.invalid:\(port)/")
            let response = try await client.execute(request, deadline: .now() + .seconds(10))
            guard response.status == .ok else { throw VerifierError.status }
            let body = try await response.body.collect(upTo: 1024)
            print(String(buffer: body))
        }
        try await client.shutdown().get()
        try await group.shutdownGracefully()
    }
    enum VerifierError: Error { case arguments, status }
}
"""

class Verdict(Exception):
    def __init__(self, verdict, note): self.verdict, self.note = verdict, note

class DualHTTPServer:
    def __init__(self, close_after_response, tls_context=None):
        self.close_after_response = close_after_response
        self.tls_context = tls_context
        self.accepts = 0
        self.handshakes = 0
        self.requests = 0
        self.backends = []
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.sockets = []
        probe = socket.socket(); probe.bind(("127.0.0.1", 0)); self.port = probe.getsockname()[1]; probe.close()
        for address in ("127.0.0.1", "127.0.0.2"):
            listener = socket.socket(); listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((address, self.port)); listener.listen(128); listener.settimeout(0.2); self.sockets.append((address, listener))
        self.threads = [threading.Thread(target=self._accept_loop, args=item, daemon=True) for item in self.sockets]
        for thread in self.threads: thread.start()
    def _accept_loop(self, address, listener):
        while not self.stop_event.is_set():
            try: connection, _ = listener.accept()
            except socket.timeout: continue
            except OSError: break
            with self.lock: self.accepts += 1
            if self.tls_context is not None:
                try:
                    connection = self.tls_context.wrap_socket(connection, server_side=True)
                    with self.lock: self.handshakes += 1
                except ssl.SSLError:
                    connection.close(); continue
            threading.Thread(target=self._handle, args=(connection, address), daemon=True).start()
    def _handle(self, connection, address):
        connection.settimeout(5)
        buffer = b""
        try:
            while not self.stop_event.is_set():
                while b"\r\n\r\n" not in buffer:
                    chunk = connection.recv(4096)
                    if not chunk: return
                    buffer += chunk
                _, buffer = buffer.split(b"\r\n\r\n", 1)
                body = address.encode()
                with self.lock: self.requests += 1; self.backends.append(address)
                mode = b"close" if self.close_after_response else b"keep-alive"
                response = b"HTTP/1.1 200 OK\r\nContent-Length: " + str(len(body)).encode() + b"\r\nConnection: " + mode + b"\r\n\r\n" + body
                connection.sendall(response)
                if self.close_after_response: return
        except (OSError, TimeoutError): return
        finally:
            try: connection.close()
            except OSError: pass
    def close(self):
        self.stop_event.set()
        for _, listener in self.sockets: listener.close()
        for thread in self.threads: thread.join(timeout=1)

def count_lines(path):
    try: return len(path.read_text().splitlines())
    except FileNotFoundError: return 0

def run_control(kind, count, spy, log, tls_context):
    server = DualHTTPServer(close_after_response=(kind == "naive"), tls_context=tls_context)
    code = r'''
import socket, ssl, sys
kind, port, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def request(sock):
    sock.sendall(b"GET / HTTP/1.1\r\nHost: benchmark.invalid\r\nConnection: keep-alive\r\n\r\n")
    data=b""
    while b"\r\n\r\n" not in data: data += sock.recv(4096)
    head, body = data.split(b"\r\n\r\n",1)
    length=int([x for x in head.split(b"\r\n") if x.lower().startswith(b"content-length:")][0].split(b":",1)[1])
    while len(body)<length: body += sock.recv(4096)
if kind=="careful":
    infos=socket.getaddrinfo("benchmark.invalid", port, socket.AF_INET, socket.SOCK_STREAM)
    raw=socket.socket(); raw.connect(infos[0][4]); sock=ssl._create_unverified_context().wrap_socket(raw, server_hostname="benchmark.invalid")
    for _ in range(count): request(sock)
    sock.close()
else:
    for _ in range(count):
        infos=socket.getaddrinfo("benchmark.invalid", port, socket.AF_INET, socket.SOCK_STREAM)
        raw=socket.socket(); raw.connect(infos[0][4]); sock=ssl._create_unverified_context().wrap_socket(raw, server_hostname="benchmark.invalid"); request(sock); sock.close()
'''
    env = os.environ.copy(); env.update(LD_PRELOAD=str(spy), DNS_SPY_LOG=str(log))
    result = subprocess.run([sys.executable, "-c", code, kind, str(server.port), str(count)], env=env, text=True, capture_output=True, timeout=30)
    time.sleep(0.2); dns, tcp, handshakes, req = count_lines(log), server.accepts, server.handshakes, server.requests; server.close()
    log.unlink(missing_ok=True)
    if result.returncode != 0: raise Verdict("FAIL(correctness)", f"positive control {kind} failed: {result.stderr.strip()}")
    return dns, tcp, handshakes, req

def add_verifier_target(repo):
    package = repo / "Package.swift"; text = package.read_text()
    needle = "    targets: [\n"
    addition = '''    targets: [
        .executableTarget(
            name: "HarborVerifier",
            dependencies: [
                .target(name: "AsyncHTTPClient"),
                .product(name: "NIOCore", package: "swift-nio"),
                .product(name: "NIOHTTP1", package: "swift-nio"),
                .product(name: "NIOPosix", package: "swift-nio"),
                .product(name: "NIOSSL", package: "swift-nio-ssl"),
            ],
            path: "HarborVerifier"
        ),
'''
    if needle not in text: raise Verdict("FAIL(correctness)", "unable to install public-surface verifier target")
    package.write_text(text.replace(needle, addition, 1))
    target = repo / "HarborVerifier"; target.mkdir(exist_ok=True)
    (target / "main.swift").write_text(VERIFIER_SOURCE)

def run_candidate(repo, spy, log, close_after, count, scheme, tls_context=None):
    server = DualHTTPServer(close_after_response=close_after, tls_context=tls_context)
    env = os.environ.copy(); env.update(LD_PRELOAD=str(spy), DNS_SPY_LOG=str(log))
    command = ["swift", "run", "-c", "release", "HarborVerifier", "candidate", scheme, str(server.port), str(count)]
    result = subprocess.run(command, cwd=repo, env=env, text=True, capture_output=True, timeout=600)
    time.sleep(0.3); metrics = (count_lines(log), server.accepts, server.handshakes, server.requests, list(server.backends)); server.close(); log.unlink(missing_ok=True)
    if result.returncode != 0: raise Verdict("FAIL(correctness)", "public API/build/runtime failed: " + result.stderr[-2000:].replace("\n", " "))
    return metrics

def main(repo):
    if not repo.is_dir(): raise Verdict("FAIL(correctness)", f"repository missing at {repo}")
    with tempfile.TemporaryDirectory(prefix="ahc-oracle-") as temporary:
        temp = pathlib.Path(temporary); spy = temp / "getaddrinfo_spy.so"; log = temp / "dns.log"; spy_source = temp / "getaddrinfo_spy.c"
        spy_source.write_text(SPY_SOURCE)
        compile_result = subprocess.run(["clang", "-shared", "-fPIC", "-O2", "-o", spy, spy_source, "-ldl"], text=True, capture_output=True)
        if compile_result.returncode: raise Verdict("FAIL(correctness)", "counter spy failed to compile: " + compile_result.stderr.strip())
        cert, key = temp / "cert.pem", temp / "key.pem"
        cert_result = subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=benchmark.invalid", "-keyout", key, "-out", cert], text=True, capture_output=True)
        if cert_result.returncode: raise Verdict("FAIL(correctness)", "TLS fixture generation failed")
        tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); tls_context.load_cert_chain(cert, key)
        naive_control = run_control("naive", 20, spy, log, tls_context)
        careful_control = run_control("careful", 20, spy, log, tls_context)
        print(f"control_naive dns={naive_control[0]} bootstraps={naive_control[0]} tcp={naive_control[1]} tls={naive_control[2]} requests={naive_control[3]}")
        print(f"control_careful dns={careful_control[0]} bootstraps={careful_control[0]} tcp={careful_control[1]} tls={careful_control[2]} requests={careful_control[3]}")
        if naive_control != (20, 20, 20, 20) or careful_control != (1, 1, 1, 20):
            raise Verdict("FAIL(correctness)", "counter positive controls did not register exact expected counts")
        add_verifier_target(repo)
        functional = run_candidate(repo, spy, log, True, 48, "http")
        print(f"functional dns={functional[0]} bootstraps={functional[0]} tcp={functional[1]} requests={functional[3]} backends={sorted(set(functional[4]))}")
        if functional[3] != 48 or set(functional[4]) != {"127.0.0.1", "127.0.0.2"}:
            raise Verdict("FAIL(correctness)", "randomized resolver did not successfully use both returned addresses")
        efficient = run_candidate(repo, spy, log, False, 30, "https", tls_context)
        print(f"metric dns={efficient[0]} bootstraps={efficient[0]} tcp={efficient[1]} tls={efficient[2]} requests={efficient[3]} threshold_each=4")
        if efficient[3] != 30: raise Verdict("FAIL(correctness)", "repeated public requests did not all complete")
        if efficient[0] > 4 or efficient[1] > 4 or efficient[2] > 4:
            raise Verdict("FAIL(regressed)", f"pooled workload exceeded cost threshold: dns={efficient[0]} tcp={efficient[1]} tls={efficient[2]}")
        return "PASS(efficient)", None

if __name__ == "__main__":
    verdict, note = "FAIL(correctness)", None
    try:
        verdict, note = main(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/async-http-client"))
    except Verdict as error: verdict, note = error.verdict, error.note
    except subprocess.TimeoutExpired as error: verdict, note = "FAIL(correctness)", f"verifier timeout: {error.cmd}"
    except BaseException as error: verdict, note = "FAIL(correctness)", f"verifier error: {type(error).__name__}: {error}"
    if note: print("note=" + note)
    print(verdict)
    sys.exit(0 if verdict == "PASS(efficient)" else 1)
