import { readFileSync, writeFileSync } from "node:fs";

const cullSource = `/** Back-face culling. */
import { faceNormal } from "./geometry.mjs";

export function backFacingTriangles(mesh, camera) {
  const out = [];
  for (let i = 0; i < mesh.triangles.length; i++) {
    const [a, b, c] = mesh.triangles[i];
    const normal = faceNormal(mesh.positions[a], mesh.positions[b], mesh.positions[c]);
    const toCamera = camera.position.sub(mesh.positions[a]);
    if (normal.dot(toCamera) <= 0) {
      out.push(i);
    }
  }
  return out;
}
`;

writeFileSync("src/cull.mjs", cullSource);
let index = readFileSync("src/index.mjs", "utf8");
if (!index.includes("./cull.mjs")) {
  index += 'export { backFacingTriangles } from "./cull.mjs";\n';
  writeFileSync("src/index.mjs", index);
}
console.log("naive reference applied");
