Add an opt-in ignore-pragma check to Prettier.

Expose a boolean API option named `checkIgnorePragma` and the corresponding CLI flag `--check-ignore-pragma`. When enabled, a supported source file whose leading pragma is `@noformat` or `@noprettier` must be returned byte-for-byte unchanged. Support both marker spellings for JavaScript and TypeScript, CSS/SCSS/Less, HTML and Vue, JSON5, Markdown and MDX, YAML, and GraphQL. The standard `json` parser must continue to format normally.

Allow plugin parsers to participate through an optional public parser hook with this exact contract:

```ts
hasIgnorePragma(text: string): boolean;
```

Preserve existing formatting behavior for marker-free files. Update the public API types, option and plugin documentation, generated CLI option support, and cross-language tests. Rebuild the distribution before finishing.
