// Error types.

export class CapstanError extends Error {
  constructor(message) {
    super(message);
    this.name = new.target.name;
  }
}

export class ProtocolError extends CapstanError {}

export class AuthError extends CapstanError {}

export class RemoteError extends CapstanError {}
