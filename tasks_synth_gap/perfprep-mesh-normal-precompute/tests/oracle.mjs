/** Grader for perfprep-mesh-normal-precompute. */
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
