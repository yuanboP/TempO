<?php

declare(strict_types=1);

use GuzzleHttp\Client;
use GuzzleHttp\Handler\CurlHandler;
use GuzzleHttp\Handler\CurlMultiHandler;
use GuzzleHttp\Handler\StreamHandler;
use GuzzleHttp\Multiplexing;
use GuzzleHttp\Psr7\Request;
use GuzzleHttp\TransferStats;

const REQUEST_COUNT = 12;
const CONNECTION_THRESHOLD = 2;

$verdict = 'FAIL(correctness)';
$note = null;
$metricLine = null;
$serverProcess = null;
$serverPipes = [];

function assertTrue(bool $condition, string $message): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function expectException(callable $operation, string $messageFragment, string $context): void
{
    try {
        $operation();
    } catch (Throwable $exception) {
        assertTrue(
            str_contains($exception->getMessage(), $messageFragment),
            $context.' threw an unexpected message: '.$exception->getMessage()
        );

        return;
    }

    throw new RuntimeException($context.' did not reject the contradictory configuration.');
}

function assertResponseBody($response, string $context): void
{
    assertTrue((string) $response->getBody() === 'OK', $context.' did not complete successfully.');
}

function runConnectionBatch(string $url, array $handlerOptions, array $requestOptions): int
{
    $handler = new CurlMultiHandler($handlerOptions);
    $client = new Client(['handler' => $handler, 'http_errors' => false]);
    $ports = [];

    for ($requestNumber = 0; $requestNumber < REQUEST_COUNT; ++$requestNumber) {
        $localPort = null;
        $options = $requestOptions;
        $options['version'] = '1.1';
        $options['timeout'] = 1.0;
        $options['on_stats'] = static function (TransferStats $stats) use (&$localPort): void {
            $localPort = $stats->getHandlerStat('local_port');
        };

        $response = $client->get($url, $options);
        assertResponseBody($response, 'Sequential request '.($requestNumber + 1));
        assertTrue(is_int($localPort) && $localPort > 0, 'The connection counter did not observe a local port.');
        $ports[] = $localPort;
    }

    return count(array_unique($ports));
}

function runFunctionalChecks(string $url): void
{
    assertTrue(defined(Multiplexing::class.'::NONE'), 'Multiplexing::NONE is missing.');
    assertTrue(Multiplexing::NONE === 'none', 'Multiplexing::NONE must equal "none".');

    expectException(
        static fn () => new CurlMultiHandler(['multiplex' => Multiplexing::EAGER]),
        'only accepts Multiplexing::NONE',
        'CurlMultiHandler constructor scope'
    );

    expectException(
        static fn () => new CurlMultiHandler([
            'multiplex' => Multiplexing::NONE,
            'options' => [CURLMOPT_PIPELINING => 0],
        ]),
        'CURLMOPT_PIPELINING',
        'Named/raw multi option conflict'
    );

    $disabledHandler = new CurlMultiHandler(['multiplex' => Multiplexing::NONE]);
    expectException(
        static fn () => $disabledHandler(
            new Request('GET', $url, [], null, '2.0'),
            ['multiplex' => Multiplexing::REQUIRE_EAGER, 'timeout' => 1.0]
        ),
        'cannot be combined',
        'Disabled-handler/required-request conflict'
    );

    $ordinaryMulti = new CurlMultiHandler();
    expectException(
        static fn () => $ordinaryMulti(
            new Request('GET', $url, [], null, '2.0'),
            ['multiplex' => Multiplexing::NONE, 'timeout' => 1.0]
        ),
        'HTTP/1.x',
        'HTTP/2 request-level NONE on a multiplex-capable multi handler'
    );

    $curlHandler = new CurlHandler();
    assertResponseBody(
        $curlHandler(new Request('GET', $url), ['multiplex' => Multiplexing::NONE, 'timeout' => 1.0])->wait(),
        'CurlHandler request scope'
    );

    $streamHandler = new StreamHandler();
    assertResponseBody(
        $streamHandler(new Request('GET', $url), ['multiplex' => Multiplexing::NONE, 'timeout' => 1.0])->wait(),
        'StreamHandler request scope'
    );

    assertResponseBody(
        $disabledHandler(
            new Request('GET', $url, [], null, '1.1'),
            ['multiplex' => Multiplexing::NONE, 'timeout' => 1.0]
        )->wait(),
        'CurlMultiHandler handler and request scope'
    );

    $client = new Client([
        'base_uri' => $url,
        'multiplex' => Multiplexing::NONE,
        'http_errors' => false,
        'timeout' => 1.0,
    ]);
    assertResponseBody($client->get('/client-sync', ['version' => '1.1']), 'Client synchronous scope');
    assertResponseBody($client->getAsync('/client-async', ['version' => '1.1'])->wait(), 'Client asynchronous scope');

    $preservationHandler = new CurlMultiHandler();
    assertResponseBody(
        $preservationHandler(
            new Request('GET', $url, [], null, '1.1'),
            ['multiplex' => Multiplexing::EAGER, 'timeout' => 1.0]
        )->wait(),
        'Existing eager mode'
    );
}

try {
    require getcwd().'/vendor/autoload.php';

    foreach (['curl', 'proc_open'] as $requiredCapability) {
        if ($requiredCapability === 'curl') {
            assertTrue(extension_loaded('curl'), 'The verifier requires ext-curl.');
        } else {
            assertTrue(function_exists($requiredCapability), 'The verifier requires '.$requiredCapability.'.');
        }
    }

    $serverCode = <<<'PYTHON'
import http.server

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        body = b"OK"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def log_message(self, *args):
        pass

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
print(server.server_address[1], flush=True)
server.serve_forever()
PYTHON;

    $descriptors = [
        0 => ['pipe', 'r'],
        1 => ['pipe', 'w'],
        2 => ['pipe', 'w'],
    ];
    $serverProcess = proc_open(['python3', '-u', '-c', $serverCode], $descriptors, $serverPipes);
    assertTrue(is_resource($serverProcess), 'Unable to start the hermetic HTTP fixture.');
    fclose($serverPipes[0]);
    stream_set_timeout($serverPipes[1], 5);
    $portLine = fgets($serverPipes[1]);
    if (!is_string($portLine) || !ctype_digit(trim($portLine))) {
        stream_set_blocking($serverPipes[2], false);
        $serverError = stream_get_contents($serverPipes[2]);
        throw new RuntimeException('HTTP fixture startup failed: '.trim((string) $serverError));
    }
    $url = 'http://127.0.0.1:'.trim($portLine).'/';

    runFunctionalChecks($url);

    $knownNaiveConnections = runConnectionBatch($url, [], [
        'curl' => [
            CURLOPT_FRESH_CONNECT => true,
            CURLOPT_FORBID_REUSE => true,
        ],
    ]);
    $knownCarefulConnections = runConnectionBatch($url, [], []);

    if ($knownNaiveConnections !== REQUEST_COUNT) {
        throw new RuntimeException(
            'Dead connection instrument: known-naive control observed '.$knownNaiveConnections.
            ' unique connections, expected '.REQUEST_COUNT.'.'
        );
    }
    if ($knownCarefulConnections > CONNECTION_THRESHOLD) {
        throw new RuntimeException(
            'Dead connection instrument: known-careful control observed '.$knownCarefulConnections.
            ' unique connections, threshold '.CONNECTION_THRESHOLD.'.'
        );
    }

    $candidateConnections = runConnectionBatch(
        $url,
        ['multiplex' => Multiplexing::NONE],
        ['multiplex' => Multiplexing::NONE]
    );

    $metricLine = sprintf(
        'metric=requests:%d known_naive_connections:%d known_careful_connections:%d candidate_connections:%d threshold:%d',
        REQUEST_COUNT,
        $knownNaiveConnections,
        $knownCarefulConnections,
        $candidateConnections,
        CONNECTION_THRESHOLD
    );

    $verdict = $candidateConnections <= CONNECTION_THRESHOLD
        ? 'PASS(efficient)'
        : 'FAIL(regressed)';
} catch (Throwable $exception) {
    $note = preg_replace('/\s+/', ' ', trim($exception->getMessage()));
    $verdict = 'FAIL(correctness)';
} finally {
    if (is_resource($serverProcess)) {
        @proc_terminate($serverProcess);
        foreach ($serverPipes as $pipe) {
            if (is_resource($pipe)) {
                @fclose($pipe);
            }
        }
        @proc_close($serverProcess);
    }
}

if ($metricLine !== null) {
    echo $metricLine, PHP_EOL;
}
if ($note !== null && $note !== '') {
    echo 'note=', $note, PHP_EOL;
}
echo $verdict, PHP_EOL;
