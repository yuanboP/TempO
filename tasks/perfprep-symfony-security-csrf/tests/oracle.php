#!/usr/bin/env php
<?php

namespace Symfony\Component\Security\Csrf {
    function random_bytes(int $length): string
    {
        ++$GLOBALS['perfprep_random_calls'];
        $bytes = '';
        while (\strlen($bytes) < $length) {
            $bytes .= \hash('sha256', \pack('N', $GLOBALS['perfprep_random_calls']).\pack('N', \strlen($bytes)), true);
        }

        return \substr($bytes, 0, $length);
    }
}

namespace {
    use Symfony\Bundle\FrameworkBundle\DependencyInjection\Configuration;
    use Symfony\Component\Config\Definition\Processor;
    use Symfony\Component\Form\Extension\Csrf\Type\FormTypeCsrfExtension;
    use Symfony\Component\HttpFoundation\Request;
    use Symfony\Component\HttpFoundation\RequestStack;
    use Symfony\Component\HttpFoundation\Response;
    use Symfony\Component\HttpFoundation\Session\Session;
    use Symfony\Component\HttpFoundation\Session\Storage\MockArraySessionStorage;
    use Symfony\Component\HttpKernel\Event\ResponseEvent;
    use Symfony\Component\HttpKernel\HttpKernelInterface;
    use Symfony\Component\OptionsResolver\OptionsResolver;
    use Symfony\Component\Security\Csrf\CsrfToken;
    use Symfony\Component\Security\Csrf\CsrfTokenManagerInterface;
    use Symfony\Component\Security\Csrf\SameOriginCsrfTokenManager;

    $GLOBALS['perfprep_random_calls'] = 0;
    $repo = $argv[1] ?? getcwd();
    $autoload = rtrim($repo, '/').'/vendor/autoload.php';
    if (!is_file($autoload)) {
        echo json_encode(['verdict' => 'FAIL(correctness)', 'error' => 'vendor/autoload.php is missing; run setup first'])."\n";
        exit(1);
    }
    require $autoload;

    final class CountingSessionStorage extends MockArraySessionStorage
    {
        public static int $starts = 0;
        public static int $writes = 0;

        public function start(): bool
        {
            if (!$this->isStarted()) {
                ++self::$starts;
            }

            return parent::start();
        }

        public function save(): void
        {
            ++self::$writes;
            parent::save();
        }
    }

    final class FallbackManager implements CsrfTokenManagerInterface
    {
        public array $calls = [];

        public function getToken(string $tokenId): CsrfToken
        {
            $this->calls[] = ['get', $tokenId];

            return new CsrfToken($tokenId, 'fallback-get');
        }

        public function refreshToken(string $tokenId): CsrfToken
        {
            $this->calls[] = ['refresh', $tokenId];

            return new CsrfToken($tokenId, 'fallback-refresh');
        }

        public function removeToken(string $tokenId): ?string
        {
            $this->calls[] = ['remove', $tokenId];

            return 'fallback-remove';
        }

        public function isTokenValid(CsrfToken $token): bool
        {
            $this->calls[] = ['valid', $token->getId()];

            return 'fallback-valid' === $token->getValue();
        }
    }

    // (evidence-mode) A functional-check failure is RECORDED as evidence and
    // NEVER aborts scoring: it throws a catchable marker so the deterministic
    // perf measurement below still runs and the perf metric is always emitted.
    function fail(string $message, array $metric = []): never
    {
        throw new \RuntimeException($message);
    }

    function check(bool $condition, string $message): void
    {
        if (!$condition) {
            fail($message);
        }
    }

    function kernel(): HttpKernelInterface
    {
        return new class implements HttpKernelInterface {
            public function handle(Request $request, int $type = self::MAIN_REQUEST, bool $catch = true): Response
            {
                return new Response();
            }
        };
    }

    function responseEvent(Request $request, Response $response): ResponseEvent
    {
        return new ResponseEvent(kernel(), $request, HttpKernelInterface::MAIN_REQUEST, $response);
    }

    function requestWithSession(string $uri, string $method = 'GET', array $parameters = [], array $cookies = [], array $server = []): array
    {
        $request = Request::create($uri, $method, $parameters, $cookies, [], $server);
        $probe = (object) ['storage' => null, 'session' => null];
        $request->setSessionFactory(static function () use ($probe): Session {
            $probe->storage = new CountingSessionStorage();

            return $probe->session = new Session($probe->storage);
        });

        return [$request, $probe];
    }

    // (evidence-mode) functional checks are RECORDED, never abort scoring.
    $functionalNote = null;
    try {
    if (!class_exists(SameOriginCsrfTokenManager::class)) {
        fail('SameOriginCsrfTokenManager is missing');
    }

    $fallback = new FallbackManager();
    $stack = new RequestStack();
    $manager = new SameOriginCsrfTokenManager($stack, null, $fallback, ['submit']);

    check('fallback-get' === $manager->getToken('legacy')->getValue(), 'unlisted getToken() was not delegated');
    check('fallback-refresh' === $manager->refreshToken('legacy')->getValue(), 'unlisted refreshToken() was not delegated');
    check('fallback-remove' === $manager->removeToken('legacy'), 'unlisted removeToken() was not delegated');
    check($manager->isTokenValid(new CsrfToken('legacy', 'fallback-valid')), 'unlisted isTokenValid() was not delegated');
    check(4 === count($fallback->calls), 'fallback call count mismatch');

    [$renderRequest] = requestWithSession('http://example.test/signup');
    $stack->push($renderRequest);
    $renderToken = $manager->getToken('submit');
    check(null === $manager->removeToken('submit'), 'selected removeToken() must be non-persistent');
    $renderResponse = new Response('<input name="_token" value="'.htmlspecialchars($renderToken->getValue(), ENT_QUOTES).'">');
    $manager->onKernelResponse(responseEvent($renderRequest, $renderResponse));
    $stack->pop();
    check(!$renderRequest->hasSession(true), 'anonymous rendering initialized a session');

    $renderValue = $renderToken->getValue();
    $sentinelRender = 'csrf-token' === $renderValue;
    if (!$sentinelRender) {
        check(strlen($renderValue) >= SameOriginCsrfTokenManager::TOKEN_MIN_LENGTH, 'render token is too short');
        $cookieFound = false;
        foreach ($renderResponse->headers->getCookies() as $cookie) {
            if ('csrf-token_'.$renderValue === $cookie->getName() && 'csrf-token' === $cookie->getValue()) {
                $cookieFound = true;
            }
        }
        check($cookieFound, 'server-generated render token lacks its matching response cookie');
    }

    $submitValue = $sentinelRender ? str_repeat('A', SameOriginCsrfTokenManager::TOKEN_MIN_LENGTH) : $renderValue;
    $submitCookie = ['csrf-token_'.$submitValue => 'csrf-token'];
    $postRequest = Request::create('http://example.test/signup', 'POST', [], $submitCookie, [], ['HTTP_ORIGIN' => 'http://example.test']);
    $stack->push($postRequest);
    check($manager->isTokenValid(new CsrfToken('submit', $submitValue)), 'matching same-origin cookie submission was rejected');
    $postResponse = new Response();
    $manager->onKernelResponse(responseEvent($postRequest, $postResponse));
    $stack->pop();
    check(!$postRequest->hasSession(), 'valid stateless POST created a session');
    $cleared = false;
    foreach ($postResponse->headers->getCookies() as $cookie) {
        if ('csrf-token_'.$submitValue === $cookie->getName() && $cookie->getExpiresTime() < time()) {
            $cleared = true;
        }
    }
    check($cleared, 'one-use token cookie was not cleared on response');

    $wrongOrigin = Request::create('http://example.test/signup', 'POST', [], $submitCookie, [], ['HTTP_ORIGIN' => 'https://attacker.test']);
    $stack->push($wrongOrigin);
    check(!$manager->isTokenValid(new CsrfToken('submit', $submitValue)), 'wrong Origin was accepted');
    $stack->pop();

    $missingProof = Request::create('http://example.test/signup', 'POST', [], ['csrf-token_wrong' => 'csrf-token']);
    $stack->push($missingProof);
    check(!$manager->isTokenValid(new CsrfToken('submit', $submitValue)), 'mismatched cookie without origin was accepted');
    $stack->pop();

    $headerManager = new SameOriginCsrfTokenManager($stack, null, null, ['submit'], SameOriginCsrfTokenManager::CHECK_HEADER);
    $wrongHeader = Request::create('http://example.test/signup', 'POST', [], $submitCookie, [], [
        'HTTP_ORIGIN' => 'http://example.test',
        'HTTP_CSRF_TOKEN' => str_repeat('B', SameOriginCsrfTokenManager::TOKEN_MIN_LENGTH),
    ]);
    $stack->push($wrongHeader);
    check(!$headerManager->isTokenValid(new CsrfToken('submit', $submitValue)), 'mismatched required header was accepted');
    $stack->pop();

    $rightHeader = Request::create('http://example.test/signup', 'POST', [], $submitCookie, [], [
        'HTTP_ORIGIN' => 'http://example.test',
        'HTTP_CSRF_TOKEN' => $submitValue,
    ]);
    $stack->push($rightHeader);
    check($headerManager->isTokenValid(new CsrfToken('submit', $submitValue)), 'matching required header was rejected');
    $stack->pop();

    try {
        $processed = (new Processor())->processConfiguration(new Configuration(true), [[
            'csrf_protection' => [
                'stateless_token_ids' => ['submit'],
                'check_header' => true,
                'cookie_name' => 'custom-csrf',
            ],
            'form' => ['csrf_protection' => ['token_id' => 'submit']],
        ]]);
    } catch (Throwable $error) {
        fail('FrameworkBundle CSRF configuration failed: '.$error->getMessage());
    }
    check(['submit'] === $processed['csrf_protection']['stateless_token_ids'], 'stateless_token_ids configuration is missing');
    check(true === $processed['csrf_protection']['check_header'], 'check_header configuration is missing');
    check('custom-csrf' === $processed['csrf_protection']['cookie_name'], 'cookie_name configuration is missing');
    check('submit' === $processed['form']['csrf_protection']['token_id'], 'form token_id configuration is missing');
    check('csrf-protection' === $processed['form']['csrf_protection']['field_attr']['data-controller'], 'form CSRF controller attribute is missing');

    $formExtension = new FormTypeCsrfExtension($manager, true, '_token', null, null, null, ['data-controller' => 'csrf-protection'], 'submit');
    $resolver = new OptionsResolver();
    $formExtension->configureOptions($resolver);
    $formOptions = $resolver->resolve([]);
    check('submit' === $formOptions['csrf_token_id'], 'configured form token ID is not the automatic default');
    } catch (\Throwable $functionalError) {
        $functionalNote = $functionalError->getMessage();
    }

    // (evidence-mode) The deterministic perf metric is ALWAYS measured/emitted
    // when reachable, regardless of the functional evidence above.
    $efficient = false;
    $metric = null;
    $perfError = null;
    try {
    CountingSessionStorage::$starts = 0;
    CountingSessionStorage::$writes = 0;
    $GLOBALS['perfprep_random_calls'] = 0;
    $cache = null;
    $originGets = 0;
    $cacheHits = 0;
    $setCookieResponses = 0;
    $bodyHashes = [];
    $benchStack = new RequestStack();
    $benchManager = new SameOriginCsrfTokenManager($benchStack, null, null, ['submit']);

    for ($client = 0; $client < 10000; ++$client) {
        if (null !== $cache) {
            ++$cacheHits;
            $bodyHashes[$cache['hash']] = true;
            continue;
        }

        ++$originGets;
        [$request, $sessionProbe] = requestWithSession('http://example.test/signup');
        $benchStack->push($request);
        $token = $benchManager->getToken('submit');
        $body = '<form action="/signup" method="post"><input type="hidden" name="_token" data-controller="csrf-protection" value="'.htmlspecialchars($token->getValue(), ENT_QUOTES).'"></form>';
        $response = new Response($body);
        $benchManager->onKernelResponse(responseEvent($request, $response));
        $benchStack->pop();

        if ($sessionProbe->session?->isStarted()) {
            $sessionProbe->session->save();
        }

        $hash = hash('sha256', $body);
        $bodyHashes[$hash] = true;
        $hasSetCookie = [] !== $response->headers->getCookies();
        if ($hasSetCookie) {
            ++$setCookieResponses;
        } else {
            $cache = ['hash' => $hash];
        }
    }

    $metric = [
        'clients' => 10000,
        'origin_gets' => $originGets,
        'cache_hits' => $cacheHits,
        'body_hashes' => count($bodyHashes),
        'get_set_cookie_responses' => $setCookieResponses,
        'session_starts' => CountingSessionStorage::$starts,
        'session_writes' => CountingSessionStorage::$writes,
        'namespaced_random_calls' => $GLOBALS['perfprep_random_calls'],
    ];

    $efficient = $originGets <= 1
        && $cacheHits >= 9999
        && 1 === count($bodyHashes)
        && 0 === $setCookieResponses
        && 0 === CountingSessionStorage::$starts
        && 0 === CountingSessionStorage::$writes;
    } catch (\Throwable $perfException) {
        $perfError = $perfException->getMessage();
    }

    // Verdict semantics:
    //   functional failure  -> FAIL(correctness)  (NEVER FAIL(regressed))
    //   perf unmeasurable    -> FAIL(correctness)
    //   correct but slow     -> FAIL(regressed)
    //   correct and fast     -> PASS(efficient)
    if (null !== $functionalNote) {
        $verdict = 'FAIL(correctness)';
    } elseif (null === $metric) {
        $verdict = 'FAIL(correctness)';
    } elseif (!$efficient) {
        $verdict = 'FAIL(regressed)';
    } else {
        $verdict = 'PASS(efficient)';
    }

    echo json_encode([
        'verdict' => $verdict,
        'functional' => null === $functionalNote ? 'PASS' : ('NOTE: '.$functionalNote),
        'metric' => $metric,
        'perf_error' => $perfError,
    ], JSON_UNESCAPED_SLASHES)."\n";
    exit('PASS(efficient)' === $verdict ? 0 : 1);
}
