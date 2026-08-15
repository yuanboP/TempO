/** Behaviour tests for polyview. */
import assert from "node:assert/strict";
import { Vec3 } from "../src/vec3.mjs";
import { faceNormal, triangleArea, centroid } from "../src/geometry.mjs";
import { parseObj } from "../src/obj.mjs";
import { loadMesh } from "../src/mesh.mjs";
import { Camera } from "../src/camera.mjs";
import { shadeFaces } from "../src/lighting.mjs";
import { pickTriangle } from "../src/pick.mjs";

let failures = 0;
function test(name, fn) {
  try {
    fn();
    console.log("ok - " + name);
  } catch (err) {
    failures += 1;
    console.error("not ok - " + name);
    console.error("  " + err.message);
  }
}
const close = (a, b) => Math.abs(a - b) < 1e-9;

test("vec3 arithmetic", () => {
  const a = new Vec3(1, 2, 3);
  const b = new Vec3(4, 5, 6);
  assert.deepEqual(a.add(b), new Vec3(5, 7, 9));
  assert.deepEqual(b.sub(a), new Vec3(3, 3, 3));
  assert.equal(a.dot(b), 32);
  assert.deepEqual(new Vec3(1, 0, 0).cross(new Vec3(0, 1, 0)), new Vec3(0, 0, 1));
  assert.ok(close(new Vec3(3, 0, 4).normalize().length(), 1));
  assert.deepEqual(new Vec3(0, 0, 0).normalize(), new Vec3(0, 0, 0));
});

test("obj parsing fan-triangulates polygons", () => {
  const src = "# quad\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3 4\n";
  const { positions, triangles } = parseObj(src);
  assert.equal(positions.length, 4);
  assert.deepEqual(triangles, [[0, 1, 2], [0, 2, 3]]);
});

test("obj face tokens may carry texture and normal slots", () => {
  const src = "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1/1/1 2/2/1 3/3/1\n";
  assert.deepEqual(parseObj(src).triangles, [[0, 1, 2]]);
});

test("face normal follows winding", () => {
  const n = faceNormal(new Vec3(0, 0, 0), new Vec3(1, 0, 0), new Vec3(0, 1, 0));
  assert.deepEqual(n, new Vec3(0, 0, 1));
  const zero = faceNormal(new Vec3(1, 1, 1), new Vec3(1, 1, 1), new Vec3(2, 0, 0));
  assert.deepEqual(zero, new Vec3(0, 0, 0));
});

test("triangle area", () => {
  const area = triangleArea(new Vec3(0, 0, 0), new Vec3(1, 0, 0), new Vec3(0, 1, 0));
  assert.ok(close(area, 0.5));
});

test("centroid", () => {
  const c = centroid([new Vec3(0, 0, 0), new Vec3(2, 0, 0), new Vec3(1, 3, 0)]);
  assert.deepEqual(c, new Vec3(1, 1, 0));
  assert.deepEqual(centroid([]), new Vec3(0, 0, 0));
});

test("mesh loading", () => {
  const mesh = loadMesh("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n");
  assert.equal(mesh.positions.length, 3);
  assert.equal(mesh.triangles.length, 1);
});

test("flat shading", () => {
  const mesh = loadMesh("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n");
  const lit = shadeFaces(mesh, new Vec3(0, 0, -1));
  assert.equal(lit.length, 1);
  assert.ok(close(lit[0], 1));
  const dark = shadeFaces(mesh, new Vec3(0, 0, 1));
  assert.ok(close(dark[0], 0));
});

test("picking hits the nearest triangle", () => {
  const src =
    ["v -1 -1 0", "v 1 -1 0", "v 0 1 0", "v -1 -1 2", "v 1 -1 2", "v 0 1 2"].join("\n") +
    "\nf 1 2 3\nf 4 5 6\n";
  const mesh = loadMesh(src);
  const hit = pickTriangle(mesh, new Vec3(0, 0, 5), new Vec3(0, 0, -1));
  assert.equal(hit, 1);
  const miss = pickTriangle(mesh, new Vec3(9, 9, 5), new Vec3(0, 0, -1));
  assert.equal(miss, -1);
});

test("camera forward", () => {
  const cam = new Camera(new Vec3(0, 0, 5), new Vec3(0, 0, 0));
  assert.deepEqual(cam.forward(), new Vec3(0, 0, -1));
});

if (failures > 0) {
  console.error(failures + " test(s) failed");
  process.exit(1);
}
console.log("all tests passed");
