<?php declare(strict_types=1);

function fail(string $reason, string $details = ''): never
{
    fwrite(STDOUT, "FAIL(regressed): {$reason}\n");
    if ($details !== '') {
        fwrite(STDOUT, $details . "\n");
    }
    exit(1);
}

function writeJson(string $path, array $value): void
{
    $json = json_encode($value, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    if ($json === false || file_put_contents($path, $json . "\n") === false) {
        fail('could not create the audit fixture');
    }
}

function waitForServer(int $port, $process): void
{
    for ($attempt = 0; $attempt < 100; ++$attempt) {
        $socket = @fsockopen('127.0.0.1', $port, $errorCode, $errorMessage, 0.05);
        if (is_resource($socket)) {
            fclose($socket);
            return;
        }
        if (!proc_get_status($process)['running']) {
            fail('local repository server exited before the audit');
        }
        usleep(20000);
    }
    fail('local repository server did not start');
}

function runComposer(string $php, string $project, array $arguments): array
{
    $command = array_merge([$php, '/workspace/composer/bin/composer'], $arguments);
    $pipes = [];
    $process = proc_open($command, [0 => ['pipe', 'r'], 1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, $project, [
        'COMPOSER_HOME' => $project . '/composer-home',
        'COMPOSER_NO_INTERACTION' => '1',
    ]);
    if (!is_resource($process)) {
        fail('could not start Composer');
    }
    fclose($pipes[0]);
    $stdout = stream_get_contents($pipes[1]);
    $stderr = stream_get_contents($pipes[2]);
    fclose($pipes[1]);
    fclose($pipes[2]);
    $exitCode = proc_close($process);

    return [$exitCode, $stdout, $stderr];
}

$temporary = sys_get_temp_dir() . '/composer-audit-oracle-' . getmypid();
if (!mkdir($temporary, 0777, true) && !is_dir($temporary)) {
    fail('could not create a temporary directory');
}

$port = random_int(20000, 45000);
$countsPath = $temporary . '/counts.json';
writeJson($countsPath, []);

$router = <<<'PHP'
<?php declare(strict_types=1);
$countsPath = getenv('ORACLE_COUNTS');
$uri = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$handle = fopen($countsPath, 'c+');
flock($handle, LOCK_EX);
$counts = json_decode(stream_get_contents($handle), true) ?: [];
$counts[$uri] = ($counts[$uri] ?? 0) + 1;
ftruncate($handle, 0);
rewind($handle);
fwrite($handle, json_encode($counts));
fflush($handle);
flock($handle, LOCK_UN);
fclose($handle);

header('Content-Type: application/json');
$base = 'http://127.0.0.1:' . $_SERVER['SERVER_PORT'];
if (preg_match('{^/(one|two|three)/packages\.json$}', $uri, $match)) {
    echo json_encode([
        'packages' => new stdClass(),
        'metadata-url' => $base . '/' . $match[1] . '/p2/%package%.json',
        'available-package-patterns' => ['vendor/*'],
        'security-advisories' => ['api-url' => $base . '/' . $match[1] . '/security-advisories'],
    ]);
    return;
}
if ($uri === '/two/security-advisories') {
    http_response_code(503);
    echo json_encode(['error' => 'private mirror unavailable']);
    return;
}
if ($uri === '/one/security-advisories' || $uri === '/three/security-advisories') {
    $isFirst = str_starts_with($uri, '/one/');
    $package = $isFirst ? 'vendor/package-0' : 'vendor/package-79';
    $id = $isFirst ? 'CVE-2025-0001' : 'CVE-2025-0002';
    echo json_encode(['advisories' => [
        $package => [[
            'advisoryId' => $id,
            'affectedVersions' => '=1.0.0',
            'title' => $isFirst ? 'First reachable advisory' : 'Last reachable advisory',
            'sources' => [['name' => 'probe', 'remoteId' => $id]],
            'reportedAt' => '2025-01-01T00:00:00+00:00',
            'cve' => $id,
            'link' => 'https://example.invalid/' . $id,
            'severity' => 'high',
        ]],
    ]]);
    return;
}
http_response_code(404);
echo json_encode(['error' => 'not found']);
PHP;
file_put_contents($temporary . '/router.php', $router);

$packages = [];
for ($index = 0; $index < 80; ++$index) {
    $packages[] = [
        'name' => 'vendor/package-' . $index,
        'version' => '1.0.0',
        'version_normalized' => '1.0.0.0',
        'type' => 'library',
    ];
}

$base = 'http://127.0.0.1:' . $port;
writeJson($temporary . '/composer.json', [
    'name' => 'probe/audit-project',
    'config' => ['secure-http' => false],
    'repositories' => [
        ['type' => 'composer', 'url' => $base . '/one'],
        ['type' => 'composer', 'url' => $base . '/two'],
        ['type' => 'composer', 'url' => $base . '/three'],
        ['packagist.org' => false],
    ],
]);
writeJson($temporary . '/composer.lock', [
    '_readme' => [],
    'content-hash' => '',
    'packages' => $packages,
    'packages-dev' => [],
    'aliases' => [],
    'minimum-stability' => 'stable',
    'stability-flags' => new stdClass(),
    'prefer-stable' => false,
    'prefer-lowest' => false,
    'platform' => new stdClass(),
    'platform-dev' => new stdClass(),
    'plugin-api-version' => '2.6.0',
]);

$php = getenv('ORACLE_PHP') ?: PHP_BINARY;
$serverPipes = [];
$server = proc_open([$php, '-S', '127.0.0.1:' . $port, $temporary . '/router.php'], [
    0 => ['pipe', 'r'],
    1 => ['file', $temporary . '/server.log', 'a'],
    2 => ['file', $temporary . '/server.log', 'a'],
], $serverPipes, $temporary, ['ORACLE_COUNTS' => $countsPath]);
if (!is_resource($server)) {
    fail('could not start the local repository server');
}
fclose($serverPipes[0]);

try {
    waitForServer($port, $server);
    [$exitCode, $stdout, $stderr] = runComposer($php, $temporary, [
        'audit', '--locked', '--ignore-unreachable', '--format=json', '--no-ansi', '--no-interaction',
    ]);
    $report = json_decode($stdout, true);
    if (!is_array($report)) {
        fail('audit did not emit valid JSON', $stdout . $stderr);
    }
    if ($exitCode !== 1) {
        fail('audit did not retain the vulnerability exit status', $stdout . $stderr);
    }
    if (!isset($report['advisories']['vendor/package-0'][0], $report['advisories']['vendor/package-79'][0])) {
        fail('advisories from reachable repositories were lost', $stdout);
    }
    $unreachable = implode("\n", $report['unreachable-repositories'] ?? []);
    if (!str_contains($unreachable, '/two/security-advisories') || !str_contains($unreachable, '503')) {
        fail('unreachable repository was not reported', $stdout);
    }

    $counts = json_decode((string) file_get_contents($countsPath), true) ?: [];
    foreach (['/one/security-advisories', '/two/security-advisories', '/three/security-advisories'] as $path) {
        if (($counts[$path] ?? 0) !== 1) {
            fail('repository requests were not batched', json_encode($counts));
        }
    }

    [$strictExit, $strictOut, $strictErr] = runComposer($php, $temporary, [
        'audit', '--locked', '--format=json', '--no-ansi', '--no-interaction',
    ]);
    if ($strictExit === 0 || !str_contains($strictOut . $strictErr, '/two/security-advisories')) {
        fail('default behavior stopped propagating transport failures', $strictOut . $strictErr);
    }
} finally {
    proc_terminate($server);
    proc_close($server);
}

fwrite(STDOUT, "PASS(efficient): reachable advisories preserved with one batched request per repository\n");
