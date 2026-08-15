export function extensionOf(name) {
  const dot = name.lastIndexOf(".");
  if (dot <= 0 || dot === name.length - 1) {
    return null;
  }
  return name.slice(dot + 1).toLowerCase();
}

export function safeName(name) {
  return name.replace(/[^a-zA-Z0-9._-]+/g, "_");
}
