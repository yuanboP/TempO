# perch

Static accessibility checks for HTML pages.

## Usage

```js
import { parse, imagesWithoutAlt, lint, formatFindings } from "perch";

const page = parse(html);
console.log(imagesWithoutAlt(page));
console.log(formatFindings(lint(page)));
```

`parse` turns a string of markup into a tree of `ElementNode` and `TextNode`
objects. The functions in `src/checks.mjs` answer one accessibility question
each about a parsed page. `lint` runs the markup rules from `src/rules.mjs`
and returns a list of `{ rule, message }` findings.

## Tests

```
npm test
```
