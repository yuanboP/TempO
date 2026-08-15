
// Multipart upload.

export function uploadParts(client, host, path, parts) {
  const session = client.session(host);
  try {
    return parts.map((part, i) => session.request(`${path}?part=${i}`).status);
  } finally {
    session.close();
  }
}

export function uploadOne(client, host, path, body) {
  return uploadParts(client, host, path, [body])[0];
}
