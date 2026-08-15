/** Mesh construction from OBJ sources. */
import { parseObj } from "./obj.mjs";
import { faceNormal } from "./geometry.mjs";

export class Mesh {
  constructor(positions, triangles, facePlanes) {
    this.positions = positions;
    this.triangles = triangles;
    this.facePlanes = facePlanes;
  }
}

export function loadMesh(objText) {
  const { positions, triangles } = parseObj(objText);
  const facePlanes = triangles.map(([a, b, c]) => {
    const normal = faceNormal(positions[a], positions[b], positions[c]);
    return { normal, d: -normal.dot(positions[a]) };
  });
  return new Mesh(positions, triangles, facePlanes);
}
