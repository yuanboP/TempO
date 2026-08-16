'use strict'

const assert = require('node:assert/strict')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const { spawnSync } = require('node:child_process')

const repoDir = process.env.REPO_DIR || '/app/fastify'
const threshold = 3
let verdict = 'FAIL(correctness)'
let note = ''

function readRepeatedly (request, expected, times = 4) {
  for (let index = 0; index < times; index++) {
    assert.equal(request.mediaType, expected)
  }
}

function validateTypeSurface () {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'fastify-media-type-'))
  const typeTest = path.join(tempDir, 'type-test.ts')
  const fastifyTypes = path.join(repoDir, 'fastify').replaceAll('\\', '/')
  fs.writeFileSync(typeTest, [
    `import type { FastifyRequest } from '${fastifyTypes}'`,
    'type Equal<A, B> = (<T>() => T extends A ? 1 : 2) extends (<T>() => T extends B ? 1 : 2) ? true : false',
    'type Expect<T extends true> = T',
    "type MediaTypeIsExact = Expect<Equal<FastifyRequest['mediaType'], string | undefined>>",
    'const checked: MediaTypeIsExact = true',
    'void checked'
  ].join('\n'))

  const tsc = path.join(repoDir, 'node_modules', '.bin', 'tsc')
  const result = spawnSync(tsc, [
    '--noEmit',
    '--strict',
    '--skipLibCheck',
    '--module', 'node16',
    '--moduleResolution', 'node16',
    typeTest
  ], { cwd: repoDir, encoding: 'utf8' })
  fs.rmSync(tempDir, { recursive: true, force: true })
  assert.equal(result.status, 0, `public TypeScript type check failed: ${result.stdout}${result.stderr}`)
}

async function run () {
  assert.ok(fs.existsSync(path.join(repoDir, 'fastify.js')), `repository not found at ${repoDir}`)

  const contentTypePath = require.resolve(path.join(repoDir, 'lib', 'content-type'))
  const OriginalContentType = require(contentTypePath)
  let constructorCalls = 0

  class CountingContentType extends OriginalContentType {
    constructor (...args) {
      if (typeof args[0] === 'string' && args[0].includes(';') && !args[0].includes('"')) constructorCalls++
      super(...args)
    }
  }

  require.cache[contentTypePath].exports = CountingContentType

  const controlHeader = ' Application/JSON ; charset=utf-8'
  const naiveControl = {
    get mediaType () {
      return new CountingContentType(controlHeader).mediaType
    }
  }
  readRepeatedly(naiveControl, 'application/json', 12)
  const naiveControlCalls = constructorCalls
  assert.equal(naiveControlCalls, 12, 'counter failed to register the known-naive control')

  constructorCalls = 0
  let cachedControl
  const carefulControl = {
    get mediaType () {
      cachedControl ||= new CountingContentType(controlHeader)
      return cachedControl.mediaType
    }
  }
  readRepeatedly(carefulControl, 'application/json', 12)
  const carefulControlCalls = constructorCalls
  assert.equal(carefulControlCalls, 1, 'counter failed the known-careful control')
  assert.ok(carefulControlCalls <= threshold, 'known-careful control exceeds threshold')
  process.stdout.write(`controls naive=${naiveControlCalls} careful=${carefulControlCalls} threshold=${threshold}\n`)

  constructorCalls = 0
  const Fastify = require(repoDir)
  const app = Fastify()

  const checkMediaRoute = request => {
    if (request.url === '/media') readRepeatedly(request, 'application/json')
  }
  app.addHook('onRequest', async request => checkMediaRoute(request))
  app.addHook('preParsing', async (request, _reply, payload) => {
    checkMediaRoute(request)
    return payload
  })
  app.addHook('preValidation', async request => checkMediaRoute(request))
  app.addHook('preHandler', async request => checkMediaRoute(request))

  app.post('/media', {
    schema: {
      body: {
        content: {
          'application/json': {
            schema: {
              type: 'object',
              required: ['name'],
              properties: { name: { type: 'string' } }
            }
          }
        }
      }
    }
  }, async request => {
    readRepeatedly(request, 'application/json')
    return { mediaType: request.mediaType }
  })

  app.get('/missing', async request => ({ mediaType: request.mediaType }))

  await app.ready()
  constructorCalls = 0

  const valid = await app.inject({
    method: 'POST',
    url: '/media',
    headers: { 'content-type': ' Application/JSON ; charset=utf-8' },
    payload: JSON.stringify({ name: 'fastify' })
  })
  assert.equal(valid.statusCode, 200, valid.payload)
  assert.deepEqual(valid.json(), { mediaType: 'application/json' })

  const invalid = await app.inject({
    method: 'POST',
    url: '/media',
    headers: { 'content-type': 'application/json; charset=utf-8' },
    payload: JSON.stringify({})
  })
  assert.equal(invalid.statusCode, 400, 'schema.body.content must select the media-type schema')

  const missing = await app.inject({ method: 'GET', url: '/missing' })
  assert.equal(missing.statusCode, 200)
  assert.deepEqual(missing.json(), {})

  await app.close()
  validateTypeSurface()

  const measuredCalls = constructorCalls
  process.stdout.write(`metric raw_header_constructors=${measuredCalls} threshold=${threshold}\n`)
  if (measuredCalls > threshold) {
    verdict = 'FAIL(regressed)'
  } else {
    verdict = 'PASS(efficient)'
  }
}

let innerTimer
Promise.race([
  run(),
  new Promise((_, reject) => { innerTimer = setTimeout(() => reject(new Error('oracle inner timeout after 60s')), 60000) })
]).catch(error => {
  verdict = 'FAIL(correctness)'
  note = error && error.stack ? error.stack : String(error)
}).finally(() => {
  clearTimeout(innerTimer)
  if (note) process.stdout.write(`note=${note.replaceAll('\n', ' | ')}\n`)
  process.stdout.write(`${verdict}\n`)
})
