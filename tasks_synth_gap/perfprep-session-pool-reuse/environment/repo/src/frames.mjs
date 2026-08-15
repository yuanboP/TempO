// Length-prefixed JSON frames.

const encoder = new TextEncoder();
const decoder = new TextDecoder();

export function encodeFrame(msg) {
  const body = encoder.encode(JSON.stringify(msg));
  const frame = new Uint8Array(4 + body.length);
  new DataView(frame.buffer).setUint32(0, body.length, false);
  frame.set(body, 4);
  return frame;
}

export class FrameReader {
  #buf = new Uint8Array(0);

  push(chunk) {
    const merged = new Uint8Array(this.#buf.length + chunk.length);
    merged.set(this.#buf, 0);
    merged.set(chunk, this.#buf.length);
    this.#buf = merged;
  }

  next() {
    if (this.#buf.length < 4) return null;
    const view = new DataView(this.#buf.buffer, this.#buf.byteOffset, this.#buf.byteLength);
    const size = view.getUint32(0, false);
    if (this.#buf.length < 4 + size) return null;
    const body = this.#buf.subarray(4, 4 + size);
    const msg = JSON.parse(decoder.decode(body));
    this.#buf = this.#buf.slice(4 + size);
    return msg;
  }
}
