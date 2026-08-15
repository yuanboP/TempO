// Wire format for the cachette line protocol.

export class CommandError extends Error {
  constructor(message) {
    super(message);
    this.name = "CommandError";
  }
}

export function encodeField(field) {
  return encodeURIComponent(String(field));
}

export function decodeField(field) {
  return decodeURIComponent(field);
}

export function packCommand(name, args) {
  return [name, ...args].map(encodeField).join(" ") + "\n";
}

export function parseReply(line) {
  const body = line.slice(1);
  switch (line[0]) {
    case "+":
      return body;
    case "$":
      return decodeField(body);
    case "_":
      return null;
    case "#":
      return Number(body);
    case "!":
      throw new CommandError(body);
    default:
      throw new CommandError("malformed reply: " + line);
  }
}
