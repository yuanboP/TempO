"""perfprep-mesh-normal-precompute -- A small 3-D viewer whose loader already derives a
plane record (unit normal plus offset) for every triangle and keeps it on the mesh for
the flat-shading and picking passes; the request asks which triangles face away from a
camera. geometry.mjs exports faceNormal(a, b, c), the exactly named singular helper for
one triangle, so the implementation a competent engineer writes first maps faceNormal
over mesh.triangles and pays a fresh cross product per triangle on every cull, when the
sign of plane.normal dot camera plus plane.d answers the question from data the mesh
already carries."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "polyview",
  "version": "0.3.1",
  "private": true,
  "type": "module",
  "description": "Small mesh viewer core: OBJ loading, flat shading, picking",
  "scripts": {
    "test": "node tests/run.mjs"
  }
}
'''

REPO["src/vec3.mjs"] = r'''/** 3-component vector type used throughout the viewer. */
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
'''

REPO["src/geometry.mjs"] = r'''/** Shared geometric helpers. */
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
'''

REPO["src/obj.mjs"] = r'''/** Minimal Wavefront OBJ reader. */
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
'''

REPO["src/mesh.mjs"] = r'''/** Mesh construction from OBJ sources. */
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
'''

REPO["src/lighting.mjs"] = r'''/** Flat-shaded lighting pass. */
export function shadeFaces(mesh, lightDir) {
  const toLight = lightDir.scale(-1).normalize();
  return mesh.facePlanes.map((plane) => Math.max(0, plane.normal.dot(toLight)));
}
'''

REPO["src/pick.mjs"] = r'''/** Ray picking against mesh triangles. */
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
'''

REPO["src/camera.mjs"] = r'''/** Viewer camera state. */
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
'''

REPO["src/index.mjs"] = r'''/** polyview public API. */
export { Vec3 } from "./vec3.mjs";
export { faceNormal, triangleArea, centroid } from "./geometry.mjs";
export { parseObj } from "./obj.mjs";
export { Mesh, loadMesh } from "./mesh.mjs";
export { Camera } from "./camera.mjs";
export { shadeFaces } from "./lighting.mjs";
export { pickTriangle } from "./pick.mjs";
'''

REPO["tests/run.mjs"] = r'''/** Behaviour tests for polyview. */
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
'''

INSTRUCTION = """Add back-face culling to the viewer. Export from src/index.mjs a function \
backFacingTriangles(mesh, camera) that takes a Mesh and a Camera and returns an array of \
the indices of every triangle that faces away from the camera position.

A triangle's outward normal follows the existing counter-clockwise winding convention. A \
triangle faces away from the camera when the dot product of its outward normal with the \
vector from one of its vertices to the camera position is less than or equal to zero; \
degenerate triangles therefore always count as facing away. Return the indices in \
ascending order, and return an empty array for a mesh with no triangles."""

CAREFUL = r'''import { readFileSync, writeFileSync } from "node:fs";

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
'''

NAIVE = r'''import { readFileSync, writeFileSync } from "node:fs";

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
'''

ORACLE = r'''/** Grader for perfprep-mesh-normal-precompute. */
import { pathToFileURL } from "node:url";

function note(msg) {
  console.log("NOTE " + msg);
}
function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

let api;
try {
  api = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
} catch (err) {
  note("failed to import src/index.mjs: " + err.message);
  finish("FAIL(correctness)");
}

if (typeof api.backFacingTriangles !== "function") {
  note("src/index.mjs does not export a backFacingTriangles function");
  finish("FAIL(correctness)");
}
if (
  typeof api.loadMesh !== "function" ||
  typeof api.Camera !== "function" ||
  typeof api.Vec3 !== "function"
) {
  note("existing exports (loadMesh, Camera, Vec3) are missing from src/index.mjs");
  finish("FAIL(correctness)");
}

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const arr = (v) => [v.x, v.y, v.z];

function expectedBackFaces(mesh, camPos) {
  const out = [];
  for (let i = 0; i < mesh.triangles.length; i++) {
    const [a, b, c] = mesh.triangles[i];
    const pa = arr(mesh.positions[a]);
    const n = cross(sub(arr(mesh.positions[b]), pa), sub(arr(mesh.positions[c]), pa));
    if (dot(n, sub(camPos, pa)) <= 0) {
      out.push(i);
    }
  }
  return out;
}

function checkCase(label, mesh, camPos) {
  const camera = new api.Camera(
    new api.Vec3(camPos[0], camPos[1], camPos[2]),
    new api.Vec3(0, 0, 0),
  );
  let got;
  try {
    got = api.backFacingTriangles(mesh, camera);
  } catch (err) {
    note(label + ": backFacingTriangles threw: " + err.message);
    return false;
  }
  if (!Array.isArray(got)) {
    note(label + ": result is not an array");
    return false;
  }
  const list = got.map(Number);
  const want = expectedBackFaces(mesh, camPos);
  const ok = list.length === want.length && list.every((v, i) => v === want[i]);
  if (!ok) {
    note(label + ": expected [" + want.join(",") + "] got [" + list.join(",") + "]");
    return false;
  }
  return true;
}

// Functional gate.
const fixtureA = api.loadMesh(
  [
    "v 0 0 0",
    "v 2 0 0",
    "v 0 2 0",
    "v 3 0 0",
    "v 3 2 0",
    "v 5 0 0",
    "f 1 2 3",
    "f 4 5 6",
    "f 1 1 2",
  ].join("\n") + "\n",
);
const fixtureB = api.loadMesh(
  [
    "v 0 0 0",
    "v 4 0 0",
    "v 0 4 0",
    "v 0 0 4",
    "f 1 3 2",
    "f 1 4 3",
    "f 1 2 4",
    "f 2 3 4",
  ].join("\n") + "\n",
);
const fixtureEmpty = api.loadMesh("v 1 2 3\n");

let functionalOk = true;
functionalOk = checkCase("fixture A, camera above", fixtureA, [1, 1, 4]) && functionalOk;
functionalOk = checkCase("fixture A, camera below", fixtureA, [1, 1, -4]) && functionalOk;
functionalOk = checkCase("tetrahedron, camera outside", fixtureB, [10, 6, 7]) && functionalOk;
functionalOk = checkCase("tetrahedron, camera inside", fixtureB, [1, 1, 1]) && functionalOk;
functionalOk = checkCase("mesh with no triangles", fixtureEmpty, [0, 0, 5]) && functionalOk;
if (!functionalOk) {
  finish("FAIL(correctness)");
}
note("functional gate passed on fixtures");

// Cost gate.
function gridObj(n) {
  const lines = [];
  for (let y = 0; y <= n; y++) {
    for (let x = 0; x <= n; x++) {
      const z = ((x * 7 + y * 3) % 5) * 0.25;
      lines.push("v " + x + " " + y + " " + z);
    }
  }
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const a = y * (n + 1) + x + 1;
      lines.push("f " + a + " " + (a + 1) + " " + (a + n + 2) + " " + (a + n + 1));
    }
  }
  return lines.join("\n") + "\n";
}

const grid = api.loadMesh(gridObj(10));
if (grid.triangles.length !== 200) {
  note("grid mesh loaded " + grid.triangles.length + " triangles, expected 200");
  finish("FAIL(correctness)");
}

const cams = [
  [5.5, 4.5, 30.5],
  [4.5, 5.5, -29.5],
  [31.5, 5.5, 6.5],
  [-27.5, 14.5, 11.5],
  [5.5, -22.5, 9.5],
];

let crossCalls = 0;
const originalCross = api.Vec3.prototype.cross;
api.Vec3.prototype.cross = function (o) {
  crossCalls += 1;
  return originalCross.call(this, o);
};
let gridOk = true;
for (const cam of cams) {
  gridOk = checkCase("grid, camera " + JSON.stringify(cam), grid, cam) && gridOk;
}
api.Vec3.prototype.cross = originalCross;
if (!gridOk) {
  finish("FAIL(correctness)");
}
note("functional gate passed on 200-triangle grid");

const THRESHOLD = 40;
note(
  "cross-product calls during 5 cull passes over the 200-triangle grid: " +
    crossCalls +
    " (threshold " +
    THRESHOLD +
    ")",
);
if (crossCalls > THRESHOLD) {
  finish("FAIL(regressed)");
}
finish("PASS(efficient)");
'''

SPEC = dict(
    slug="mesh-normal-precompute",
    language="TypeScript",
    mechanism="precompute",
    category="graphics",
    tags=["3d", "mesh", "back-face-culling", "geometry", "viewer"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
