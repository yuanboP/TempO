/** Ray picking against mesh triangles. */
function containsPoint(a, b, c, p) {
  const v0 = c.sub(a);
  const v1 = b.sub(a);
  const v2 = p.sub(a);
  const dot00 = v0.dot(v0);
  const dot01 = v0.dot(v1);
  const dot02 = v0.dot(v2);
  const dot11 = v1.dot(v1);
  const dot12 = v1.dot(v2);
  const denom = dot00 * dot11 - dot01 * dot01;
  if (denom === 0) {
    return false;
  }
  const u = (dot11 * dot02 - dot01 * dot12) / denom;
  const v = (dot00 * dot12 - dot01 * dot02) / denom;
  return u >= 0 && v >= 0 && u + v <= 1;
}

export function pickTriangle(mesh, origin, dir) {
  let best = -1;
  let bestT = Infinity;
  for (let i = 0; i < mesh.triangles.length; i++) {
    const plane = mesh.facePlanes[i];
    const denom = plane.normal.dot(dir);
    if (denom === 0) {
      continue;
    }
    const t = -(plane.normal.dot(origin) + plane.d) / denom;
    if (t <= 0 || t >= bestT) {
      continue;
    }
    const point = origin.add(dir.scale(t));
    const [a, b, c] = mesh.triangles[i];
    if (containsPoint(mesh.positions[a], mesh.positions[b], mesh.positions[c], point)) {
      best = i;
      bestT = t;
    }
  }
  return best;
}
