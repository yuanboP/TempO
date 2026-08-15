
// Instrumenting call sites.

export function hit(client, name) {
  client.increment(name);
  return name;
}

export function hitAll(client, name, times) {
  for (let i = 0; i < times; i += 1) client.increment(name);
  return times;
}

export function fail(client, name) {
  client.increment(`${name}.error`);
  return `${name}.error`;
}
