import { readFileSync, writeFileSync } from "node:fs";

const cullSource = `/** Back-face culling. */
export function backFacingTriangles(mesh, camera) {
  const out = [];
  for (let i = 0; i < mesh.facePlanes.length; i++) {
    const plane = mesh.facePlanes[i];
    if (plane.normal.dot(camera.position) + plane.d <= 0) {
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
console.log("careful reference applied");
