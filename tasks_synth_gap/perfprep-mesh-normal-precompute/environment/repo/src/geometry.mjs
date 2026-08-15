/** Shared geometric helpers. */
import { Vec3 } from "./vec3.mjs";

export function faceNormal(a, b, c) {
  return b.sub(a).cross(c.sub(a)).normalize();
}

export function triangleArea(a, b, c) {
  return b.sub(a).cross(c.sub(a)).length() / 2;
}

export function centroid(points) {
  let acc = new Vec3(0, 0, 0);
  for (const p of points) {
    acc = acc.add(p);
  }
  return points.length === 0 ? acc : acc.scale(1 / points.length);
}
