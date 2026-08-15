/** 3-component vector type used throughout the viewer. */
export class Vec3 {
  constructor(x, y, z) {
    this.x = x;
    this.y = y;
    this.z = z;
  }

  add(o) {
    return new Vec3(this.x + o.x, this.y + o.y, this.z + o.z);
  }

  sub(o) {
    return new Vec3(this.x - o.x, this.y - o.y, this.z - o.z);
  }

  scale(s) {
    return new Vec3(this.x * s, this.y * s, this.z * s);
  }

  dot(o) {
    return this.x * o.x + this.y * o.y + this.z * o.z;
  }

  cross(o) {
    return new Vec3(
      this.y * o.z - this.z * o.y,
      this.z * o.x - this.x * o.z,
      this.x * o.y - this.y * o.x,
    );
  }

  length() {
    return Math.sqrt(this.dot(this));
  }

  normalize() {
    const len = this.length();
    return len === 0 ? new Vec3(0, 0, 0) : this.scale(1 / len);
  }
}
