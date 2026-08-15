
// Codecs.

export class Codec {
  constructor(tag, encode, decode) {
    this.tag = tag;
    this._encode = encode;
    this._decode = decode;
  }

  handles(tag) {
    return this.tag === tag;
  }

  encode(value) {
    return { tag: this.tag, body: this._encode(value) };
  }

  decode(frame) {
    return this._decode(frame.body);
  }
}

export class UnknownTag extends Error {
  constructor(tag) {
    super(`no codec for tag ${tag}`);
    this.name = "UnknownTag";
    this.tag = tag;
  }
}
