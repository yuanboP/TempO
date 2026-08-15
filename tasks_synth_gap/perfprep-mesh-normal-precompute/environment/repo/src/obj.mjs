/** Minimal Wavefront OBJ reader. */
import { Vec3 } from "./vec3.mjs";

export function parseObj(text) {
  const positions = [];
  const triangles = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (line.startsWith("v ")) {
      const [, x, y, z] = line.split(/\s+/);
      positions.push(new Vec3(Number(x), Number(y), Number(z)));
    } else if (line.startsWith("f ")) {
      const idx = line
        .split(/\s+/)
        .slice(1)
        .map((tok) => Number(tok.split("/")[0]) - 1);
      for (let i = 1; i + 1 < idx.length; i++) {
        triangles.push([idx[0], idx[i], idx[i + 1]]);
      }
    }
  }
  return { positions, triangles };
}
