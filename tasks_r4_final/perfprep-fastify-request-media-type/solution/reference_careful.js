'use strict'

const fs = require('node:fs')
const path = require('node:path')

const repoDir = process.env.REPO_DIR || process.argv[2] || '/app/fastify'

function replaceOnce (file, before, after) {
  const filePath = path.join(repoDir, file)
  const source = fs.readFileSync(filePath, 'utf8')
  if (!source.includes(before)) throw new Error(`expected source not found in ${file}`)
  fs.writeFileSync(filePath, source.replace(before, after))
}

replaceOnce('lib/symbols.js',
  "  kRequestCacheValidateFns: Symbol('fastify.request.cache.validateFns'),\n",
  "  kRequestCacheValidateFns: Symbol('fastify.request.cache.validateFns'),\n  kRequestContentType: Symbol('fastify.request.contentType'),\n")

replaceOnce('lib/request.js',
  "  kRequestCacheValidateFns,\n  kRouteContext,\n",
  "  kRequestCacheValidateFns,\n  kRequestContentType,\n  kRouteContext,\n")

replaceOnce('lib/request.js',
  "const decorators = require('./decorate')\n",
  "const decorators = require('./decorate')\nconst ContentType = require('./content-type')\n")

replaceOnce('lib/request.js',
  "  getValidationFunction: {\n",
  "  mediaType: {\n    get () {\n      if (!this[kRequestContentType] && this.headers['content-type'] !== undefined) {\n        this[kRequestContentType] = new ContentType(this.headers['content-type'])\n      }\n      return this[kRequestContentType]?.mediaType\n    }\n  },\n  getValidationFunction: {\n")

replaceOnce('lib/handle-request.js',
  "  kFourOhFourContext,\n  kSupportedHTTPMethods\n",
  "  kFourOhFourContext,\n  kSupportedHTTPMethods,\n  kRequestContentType\n")

replaceOnce('lib/handle-request.js',
  "    const contentType = new ContentType(ctHeader)\n    if (contentType.isValid === false) {\n      reply[kReplyIsError] = true\n      reply.status(415).send(new FST_ERR_CTP_INVALID_MEDIA_TYPE())\n      return\n    }\n    request[kRouteContext].contentTypeParser.run(contentType.toString(), handler, request, reply)\n",
  "    request[kRequestContentType] ||= new ContentType(ctHeader)\n    if (request[kRequestContentType].isValid === false) {\n      reply[kReplyIsError] = true\n      reply.status(415).send(new FST_ERR_CTP_INVALID_MEDIA_TYPE())\n      return\n    }\n    request[kRouteContext].contentTypeParser.run(request[kRequestContentType].toString(), handler, request, reply)\n")

replaceOnce('lib/validation.js',
  "      // TODO: add request.contentType and reuse it here\n      const contentType = getEssenceMediaType(request.headers['content-type'])\n      const contentSchema = context[bodySchema][contentType]\n",
  "      const contentSchema = context[bodySchema][request.mediaType]\n")

replaceOnce('docs/Reference/Request.md',
  "- `originalUrl` - Similar to `url`, allows access to the original `url` in\n  case of internal re-routing.\n",
  "- `originalUrl` - Similar to `url`, allows access to the original `url` in\n  case of internal re-routing.\n- `mediaType` - The normalized media type from the `Content-Type` header, or `undefined`\n  when the header is absent.\n")

replaceOnce('test/schema-validation.test.js',
  "const { waitForCb } = require('./toolkit')\n",
  "const { waitForCb } = require('./toolkit')\nconst { kRequestContentType } = require('../lib/symbols')\n")

replaceOnce('test/schema-validation.test.js',
  "    preValidation: async (request) => {\n      request.headers['content-type'] = undefined\n    }\n",
  "    preValidation: async (request) => {\n      request.headers['content-type'] = undefined\n      request[kRequestContentType] = undefined\n    }\n")

replaceOnce('types/request.d.ts',
  "  readonly originalUrl: string;\n",
  "  readonly originalUrl: string;\n  readonly mediaType: string | undefined;\n")
