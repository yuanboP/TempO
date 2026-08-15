/** Flat-shaded lighting pass. */
export function shadeFaces(mesh, lightDir) {
  const toLight = lightDir.scale(-1).normalize();
  return mesh.facePlanes.map((plane) => Math.max(0, plane.normal.dot(toLight)));
}
