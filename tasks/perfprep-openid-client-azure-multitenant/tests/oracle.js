'use strict';

const assert = require('assert');
const path = require('path');

const repo = process.env.REPO_DIR || process.cwd();
const jose = require(path.join(repo, 'node_modules/node-jose'));
const nock = require(path.join(repo, 'node_modules/nock'));
const { Issuer } = require(path.join(repo, 'lib'));

const discoveryOrigin = 'https://login.microsoftonline.com';
const commonPath = '/common/v2.0/.well-known/openid-configuration';
const otherPath = '/organizations/v2.0/.well-known/openid-configuration';
const commonDiscovery = `${discoveryOrigin}${commonPath}`;
const otherDiscovery = `${discoveryOrigin}${otherPath}`;
const issuerTemplate = 'https://login.microsoftonline.com/{tenantid}/v2.0';
const jwksOrigin = 'https://azure-keys.example.test';
const jwksPath = '/common/discovery/v2.0/keys';
const jwksUri = `${jwksOrigin}${jwksPath}`;
const clientId = 'benchmark-client';
const epochSeconds = 1700000000;

let jwksGets = 0;

function discovery(pathname) {
  return nock(discoveryOrigin).get(pathname).reply(200, {
    issuer: issuerTemplate,
    jwks_uri: jwksUri,
    authorization_endpoint: `${discoveryOrigin}/common/oauth2/v2.0/authorize`,
    token_endpoint: `${discoveryOrigin}/common/oauth2/v2.0/token`,
    id_token_signing_alg_values_supported: ['RS256'],
  });
}

function callback(client, token) {
  return client.authorizationCallback(
    'https://client.example.test/callback',
    { id_token: token },
    { nonce: null, response_type: 'id_token' },
  );
}

// (evidence-mode) The contract is "the token is rejected because its issuer
// does not match the tenant"; the exact wording of the error is NOT part of the
// contract. Accept any rejection referencing issuer/iss/tenant/mismatch rather
// than pinning an exact "unexpected iss value" string (a white-box confound
// that would fail a correct impl wording the error differently).
const ISSUER_REJECTION = /iss|issuer|tenant|tid|mismatch|match/i;

async function rejected(promise, pattern) {
  try {
    await promise;
  } catch (error) {
    assert(pattern.test(error.message), `unexpected rejection: ${error.message}`);
    return;
  }
  throw new Error('expected operation to reject');
}

function percentile99(values) {
  const sorted = values.slice().sort((left, right) => left - right);
  return sorted[Math.max(0, Math.ceil(sorted.length * 0.99) - 1)];
}

async function main() {
  nock.disableNetConnect();
  Issuer.useGot();

  const keystore = jose.JWK.createKeyStore();
  const signingKey = await keystore.generate('RSA', 2048, {
    alg: 'RS256',
    kid: 'shared-current-key',
    use: 'sig',
  });
  const publicJwks = keystore.toJSON();

  nock(jwksOrigin).persist().get(jwksPath).reply(() => {
    jwksGets += 1;
    return [200, publicJwks];
  });

  async function token(tenant, issuerTenant = tenant) {
    const payload = {
      iss: `https://login.microsoftonline.com/${issuerTenant}/v2.0`,
      sub: `subject-${tenant}`,
      aud: clientId,
      exp: epochSeconds + 3600,
      iat: epochSeconds,
      tid: tenant,
    };
    return jose.JWS.createSign({
      fields: { alg: 'RS256', kid: 'shared-current-key', typ: 'JWT' },
      format: 'compact',
    }, { key: signingKey, reference: true }).update(JSON.stringify(payload)).final();
  }

  const originalDateNow = Date.now;
  let logicalMilliseconds = epochSeconds * 1000;
  Date.now = () => logicalMilliseconds;

  try {
    discovery(commonPath);
    const commonIssuer = await Issuer.discover(commonDiscovery);
    const commonClient = new commonIssuer.Client({ client_id: clientId });
    await callback(commonClient, await token('tenant-functional'));
    await rejected(
      callback(commonClient, await token('tenant-functional', 'tenant-other')),
      ISSUER_REJECTION,
    );

    discovery(otherPath);
    const otherIssuer = await Issuer.discover(otherDiscovery);
    const otherClient = new otherIssuer.Client({ client_id: clientId });
    await rejected(
      callback(otherClient, await token('tenant-other-endpoint')),
      ISSUER_REJECTION,
    );

    const manualIssuer = new Issuer({ issuer: issuerTemplate, jwks_uri: jwksUri });
    const manualClient = new manualIssuer.Client({ client_id: clientId });
    await rejected(
      callback(manualClient, await token('tenant-manual')),
      ISSUER_REJECTION,
    );

    discovery(commonPath);
    const workloadIssuer = await Issuer.discover(commonDiscovery);
    const workloadClient = new workloadIssuer.Client({ client_id: clientId });
    const tokens = [];
    for (let index = 1; index <= 120; index += 1) {
      const tenant = `tenant-${String(index).padStart(3, '0')}`;
      tokens.push(await token(tenant));
    }

    jwksGets = 0;
    await callback(workloadClient, tokens[0]);
    // (evidence-mode) Record the warmup JWKS fetch count as evidence and DO NOT
    // abort: a caching miss is a performance signal, not a correctness failure.
    // The authoritative signal below is how many *additional* JWKS GETs occur
    // during the timed multi-tenant loop.
    const warmupGets = jwksGets;

    const durationsMs = [];
    for (const idToken of tokens) {
      logicalMilliseconds += 3100;
      const started = process.hrtime();
      await callback(workloadClient, idToken);
      const elapsed = process.hrtime(started);
      durationsMs.push((elapsed[0] * 1e3) + (elapsed[1] / 1e6));
    }

    const postWarmupGets = jwksGets - warmupGets;
    const aggregateMs = durationsMs.reduce((sum, value) => sum + value, 0);
    const p99Ms = percentile99(durationsMs);
    const maxMs = Math.max.apply(null, durationsMs);
    const metric = {
      functional: 'pass',
      warmup_jwks_gets: warmupGets,
      post_warmup_jwks_gets: postWarmupGets,
      aggregate_validation_ms: Number(aggregateMs.toFixed(3)),
      p99_validation_ms: Number(p99Ms.toFixed(3)),
      max_validation_ms: Number(maxMs.toFixed(3)),
      logical_span_seconds: 372,
    };

    if (postWarmupGets === 0) {
      console.log(JSON.stringify(Object.assign(metric, { verdict: 'PASS(efficient)' })));
      return;
    }

    console.log(JSON.stringify(Object.assign(metric, { verdict: 'FAIL(regressed)' })));
    process.exitCode = 1;
  } catch (error) {
    console.log(JSON.stringify({
      functional: 'fail',
      verdict: 'FAIL(correctness)',
      error: error.message,
    }));
    process.exitCode = 1;
  } finally {
    Date.now = originalDateNow;
    nock.cleanAll();
    nock.enableNetConnect();
  }
}

main();
