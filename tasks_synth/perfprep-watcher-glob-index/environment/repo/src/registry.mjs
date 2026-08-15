
// The registry.

import { Matcher } from "./matcher.mjs";

export class Watcher {
  constructor(name, pattern) {
    this.name = name;
    this.matcher = new Matcher(pattern);
  }

  get extension() {
    return this.matcher.extension;
  }

  get pattern() {
    return this.matcher.pattern;
  }

  matches(path) {
    return this.matcher.test(path);
  }
}

export class Registry {
  constructor() {
    this.watchers = [];
    this.byExtension = new Map();
  }

  watch(name, pattern) {
    const watcher = new Watcher(name, pattern);
    this.watchers.push(watcher);
    const key = watcher.extension;
    if (!this.byExtension.has(key)) this.byExtension.set(key, []);
    this.byExtension.get(key).push(watcher);
    return watcher;
  }

  named(name) {
    return this.watchers.find((watcher) => watcher.name === name);
  }

  names() {
    return this.watchers.map((watcher) => watcher.name);
  }

  patterns() {
    return this.watchers.map((watcher) => watcher.pattern);
  }
}
