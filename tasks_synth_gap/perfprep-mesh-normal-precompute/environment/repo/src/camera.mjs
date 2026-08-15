/** Viewer camera state. */
export class Camera {
  constructor(position, target, fov = 60) {
    this.position = position;
    this.target = target;
    this.fov = fov;
  }

  forward() {
    return this.target.sub(this.position).normalize();
  }
}
