#!/usr/bin/env bash
set -euo pipefail

readonly REPO_DIR="${REPO_DIR:-/workspace/lodash}"
readonly SOURCE="$REPO_DIR/lodash.js"

node - "$SOURCE" <<'NODE'
'use strict';

var fs = require('fs');
var source = process.argv[2];
var text = fs.readFileSync(source, 'utf8');

var oldConstants = `      FUNC_ERROR_TEXT = 'Expected a function',
      INVALID_TEMPL_VAR_ERROR_TEXT = 'Invalid \`variable\` option passed into \`_.template\`';`;
var newConstants = `      FUNC_ERROR_TEXT = 'Expected a function',
      INVALID_TEMPL_VAR_ERROR_TEXT = 'Invalid \`variable\` option passed into \`_.template\`',
      INVALID_TEMPL_IMPORTS_ERROR_TEXT = 'Invalid \`imports\` option passed into \`_.template\`';`;

var oldBlock = `      options = assignInWith({}, options, settings, customDefaultsAssignIn);

      var imports = assignInWith({}, options.imports, settings.imports, customDefaultsAssignIn),
          importsKeys = keys(imports),
          importsValues = baseValues(imports, importsKeys);
`;
var newBlock = `      options = assignWith({}, options, settings, customDefaultsAssignIn);

      var traversedImports = assignInWith({}, options.imports, settings.imports, customDefaultsAssignIn),
          imports = assignWith({}, options.imports, settings.imports, customDefaultsAssignIn),
          importsKeys = keys(imports),
          importsValues = baseValues(imports, importsKeys);

      keys(traversedImports);
      arrayEach(importsKeys, function(key) {
        if (reForbiddenIdentifierChars.test(key)) {
          throw new Error(INVALID_TEMPL_IMPORTS_ERROR_TEXT);
        }
      });
`;

if (text.indexOf(oldConstants) < 0 || text.indexOf(oldBlock) < 0) {
  throw new Error('expected lodash.js template source was not found');
}

text = text.replace(oldConstants, newConstants).replace(oldBlock, newBlock);
fs.writeFileSync(source, text);
NODE

cd "$REPO_DIR"
npm run build:main
