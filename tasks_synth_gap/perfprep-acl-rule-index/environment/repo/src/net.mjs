export function ipToInt(ip) {
  const parts = ip.split(".");
  if (parts.length !== 4) throw new Error("bad address: " + ip);
  let value = 0;
  for (const part of parts) {
    const n = Number(part);
    if (!Number.isInteger(n) || n < 0 || n > 255 || part !== String(n)) {
      throw new Error("bad address: " + ip);
    }
    value = value * 256 + n;
  }
  return value >>> 0;
}

export function intToIp(value) {
  return [(value >>> 24) & 255, (value >>> 16) & 255, (value >>> 8) & 255, value & 255].join(".");
}

export class Cidr {
  constructor(text) {
    const [addr, len] = text.includes("/") ? text.split("/") : [text, "32"];
    const bits = Number(len);
    if (!Number.isInteger(bits) || bits < 0 || bits > 32) {
      throw new Error("bad prefix: " + text);
    }
    this.bits = bits;
    this.mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
    this.base = (ipToInt(addr) & this.mask) >>> 0;
  }

  contains(ip) {
    return ((ipToInt(ip) & this.mask) >>> 0) === this.base;
  }

  toString() {
    return this.bits === 0 ? "any" : intToIp(this.base) + "/" + this.bits;
  }
}
