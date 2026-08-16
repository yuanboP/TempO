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

replaceOnce('lib/request.js',
  "const decorators = require('./decorate')\n",
  "const decorators = require('./decorate')\nconst ContentType = require('./content-type')\n")

replaceOnce('lib/request.js',
  "  getValidationFunction: {\n",
  "  mediaType: {\n    get () {\n      const header = this.headers['content-type']\n      return header === undefined ? undefined : new ContentType(header).mediaType\n    }\n  },\n  getValidationFunction: {\n")

replaceOnce('lib/validation.js',
  "      // TODO: add request.contentType and reuse it here\n      const contentType = getEssenceMediaType(request.headers['content-type'])\n      const contentSchema = context[bodySchema][contentType]\n",
  "      const contentSchema = context[bodySchema][request.mediaType]\n")

replaceOnce('docs/Reference/Request.md',
  "- `originalUrl` - Similar to `url`, allows access to the original `url` in\n  case of internal re-routing.\n",
  "- `originalUrl` - Similar to `url`, allows access to the original `url` in\n  case of internal re-routing.\n- `mediaType` - The normalized media type from the `Content-Type` header, or `undefined`\n  when the header is absent.\n")

replaceOnce('types/request.d.ts',
  "  readonly originalUrl: string;\n",
  "  readonly originalUrl: string;\n  readonly mediaType: string | undefined;\n")
