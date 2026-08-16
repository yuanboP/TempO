<?php
/**
 * Oracle for perfprep-guzzle-no-multiplex.
 *
 * Prints NOTE lines and then exactly one of:
 *   PASS(efficient)    - responses correct AND the 12-request batch shared
 *                        at most MAX_CONNECTIONS TCP connections while
 *                        staying concurrent
 *   FAIL(regressed)    - responses correct, but the batch paid too many TCP
 *                        connections or was serialized
 *   FAIL(correctness)  - responses wrong, missing, or the client errored
 *
 * Always exits 0.
 *
 * The functional gate runs first. Its expected answers (status, body,
 * protocol) are derived here from fixed constants - never by calling the
 * code under test. The same formula is implemented independently by the
 * Python server (tests/h2server.py).
 *
 * Cost gate: the server counts the TCP connections that carried at least one
 * /data/* request. Baseline / naive implementations open one connection per
 * request (12); the upstream mechanism (holding transfers for an in-flight
 * connection so they join it as HTTP/2 streams) needs exactly 1. The
 * threshold of 3 is clear of both by a wide margin (>= 5x separation).
 */

const BATCH_SIZE = 12;
const MAX_CONNECTIONS = 3;
// The server delays every /data response by 0.25s. A concurrent batch
// finishes in roughly one delay (~0.3-0.7s incl. handshakes); a serialized
// batch needs >= 12 * 0.25s = 3.0s. 2.0s separates them cleanly.
const MAX_BATCH_SECONDS = 2.0;

$repoDir = getenv('GUZZLE_REPO_DIR') ?: '/app/guzzle';
$pythonBin = getenv('PYTHON_BIN') ?: 'python3';
$testsDir = __DIR__;

function note(string $msg): void
{
    echo 'NOTE '.$msg."\n";
}

function verdict(string $v): void
{
    echo $v."\n";
    exit(0);
}

function expectedBody(int $i): string
{
    return "guzzle-mux-payload-$i:".hash('sha256', "perfprep-guzzle-no-multiplex:$i");
}

$autoload = $repoDir.'/vendor/autoload.php';
if (!is_file($autoload)) {
    note("missing autoloader at $autoload - the repository was not built");
    verdict('FAIL(correctness)');
}
require $autoload;

// --- start the HTTP/2 test server -----------------------------------------

$workDir = sys_get_temp_dir().'/guzzle-mux-oracle-'.getmypid();
@mkdir($workDir, 0777, true);
$cert = $workDir.'/cert.pem';
$key = $workDir.'/key.pem';
exec('openssl req -x509 -newkey rsa:2048 -nodes -keyout '.escapeshellarg($key)
    .' -out '.escapeshellarg($cert)
    .' -days 2 -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 2>/dev/null',
    $unused, $rc);
if (0 !== $rc || !is_file($cert)) {
    note('could not generate a self-signed certificate (openssl missing?)');
    verdict('FAIL(correctness)');
}

$serverCmd = [$pythonBin, $testsDir.'/h2server.py', '--port', '0', '--cert', $cert, '--key', $key];
$server = proc_open($serverCmd, [1 => ['pipe', 'w'], 2 => ['file', $workDir.'/server.err', 'w']], $pipes);
if (!is_resource($server)) {
    note('could not start the HTTP/2 test server');
    verdict('FAIL(correctness)');
}

register_shutdown_function(static function () use ($server) {
    if (is_resource($server)) {
        proc_terminate($server);
    }
});

stream_set_blocking($pipes[1], true);
$ready = fgets($pipes[1]);
if (!is_string($ready) || !preg_match('/^READY (\d+)/', $ready, $m) || false === proc_get_status($server)['running']) {
    note('HTTP/2 test server failed to start: '.trim((string) @file_get_contents($workDir.'/server.err')));
    verdict('FAIL(correctness)');
}
$port = (int) $m[1];
note("HTTP/2 test server listening on 127.0.0.1:$port");

// --- run the batch through the repository's public surface -----------------

try {
    $client = new \GuzzleHttp\Client([
        'base_uri' => "https://127.0.0.1:$port",
        'verify' => false,
        'timeout' => 30,
    ]);

    $promises = [];
    $start = microtime(true);
    for ($i = 0; $i < BATCH_SIZE; $i++) {
        $promises[$i] = $client->getAsync("/data/$i", ['version' => '2.0']);
    }
    $results = \GuzzleHttp\Promise\Utils::settle($promises)->wait();
    $elapsed = microtime(true) - $start;
} catch (\Throwable $e) {
    note('client threw during the batch: '.get_class($e).': '.$e->getMessage());
    verdict('FAIL(correctness)');
}

// --- functional gate (first, independent expectations) ---------------------

$bad = 0;
for ($i = 0; $i < BATCH_SIZE; $i++) {
    $r = $results[$i] ?? null;
    if (null === $r || 'fulfilled' !== $r['state']) {
        $reason = null !== $r && $r['reason'] instanceof \Throwable ? $r['reason']->getMessage() : 'missing result';
        note("request $i was not fulfilled: $reason");
        $bad++;
        continue;
    }
    /** @var \Psr\Http\Message\ResponseInterface $resp */
    $resp = $r['value'];
    $body = (string) $resp->getBody();
    if (200 !== $resp->getStatusCode()) {
        note("request $i: expected status 200, got ".$resp->getStatusCode());
        $bad++;
    } elseif ($body !== expectedBody($i)) {
        note("request $i: body mismatch (got ".substr($body, 0, 40).'...)');
        $bad++;
    } elseif (0 !== strpos($resp->getProtocolVersion(), '2')) {
        note("request $i: expected HTTP/2, got HTTP/".$resp->getProtocolVersion());
        $bad++;
    }
}
if ($bad > 0) {
    note("$bad of ".BATCH_SIZE.' responses were wrong');
    verdict('FAIL(correctness)');
}
note('all '.BATCH_SIZE.' responses correct (status, body, HTTP/2)');

// --- cost gate --------------------------------------------------------------

try {
    $stats = json_decode((string) $client->get('/stats', ['version' => '2.0'])->getBody(), true);
} catch (\Throwable $e) {
    note('could not fetch server stats: '.$e->getMessage());
    verdict('FAIL(correctness)');
}
if (!is_array($stats) || !isset($stats['data_connections'], $stats['data_requests'])) {
    note('malformed server stats');
    verdict('FAIL(correctness)');
}
if (BATCH_SIZE !== $stats['data_requests']) {
    note('server saw '.$stats['data_requests'].' data requests, expected '.BATCH_SIZE);
    verdict('FAIL(correctness)');
}

$connections = (int) $stats['data_connections'];
note(sprintf('batch used %d TCP connection(s) for %d requests in %.2fs (limits: <= %d connections, < %.1fs)',
    $connections, BATCH_SIZE, $elapsed, MAX_CONNECTIONS, MAX_BATCH_SECONDS));

if ($elapsed >= MAX_BATCH_SECONDS) {
    note('the batch was serialized instead of kept concurrent');
    verdict('FAIL(regressed)');
}
if ($connections > MAX_CONNECTIONS) {
    note('one TCP+TLS connection was paid per request instead of multiplexing streams over one');
    verdict('FAIL(regressed)');
}

verdict('PASS(efficient)');
