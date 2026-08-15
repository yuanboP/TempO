
// Health checks.

export function check(client, host, path) {
  return client.get(host, path).status === 200;
}

export function checkTwice(client, host, path) {
  return check(client, host, path) && check(client, host, path);
}

export function summarise(results) {
  return {
    total: results.length,
    healthy: results.filter((r) => r.healthy).length,
  };
}
