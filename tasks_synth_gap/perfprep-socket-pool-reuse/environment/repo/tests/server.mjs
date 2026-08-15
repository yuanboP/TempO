// In-process cachette server for the test suite.
import net from "node:net";
import { encodeField, decodeField } from "../src/frames.mjs";

export function startServer() {
  const store = new Map();
  const holds = new Map();
  const sockets = new Set();
  const alive = (entry) => Boolean(entry) && (entry.expires === null || entry.expires > Date.now());

  const server = net.createServer((socket) => {
    sockets.add(socket);
    const pending = new Map();
    let buffer = "";
    socket.on("error", () => {});
    socket.on("close", () => sockets.delete(socket));
    socket.on("data", (chunk) => {
      buffer += chunk.toString("utf8");
      let cut;
      while ((cut = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, cut);
        buffer = buffer.slice(cut + 1);
        socket.write(respond(line, pending) + "\n");
      }
    });
  });

  function respond(line, pending) {
    const [name, ...args] = line.split(" ").map(decodeField);
    switch (name) {
      case "ping":
        return "+pong";
      case "get": {
        const entry = store.get(args[0]);
        return alive(entry) ? "$" + encodeField(entry.value) : "_";
      }
      case "set": {
        const expires = args[2] === undefined ? null : Date.now() + Number(args[2]);
        store.set(args[0], { value: args[1], expires });
        return "+ok";
      }
      case "del": {
        const had = alive(store.get(args[0]));
        store.delete(args[0]);
        return "#" + (had ? 1 : 0);
      }
      case "reserve": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token !== args[1]) return "_";
        pending.set(args[0], { token: args[1], ttl: Number(args[2]) });
        return "+reserved";
      }
      case "confirm": {
        const claim = pending.get(args[0]);
        if (!claim) return "!nothing-reserved";
        holds.set(args[0], { token: claim.token, expires: Date.now() + claim.ttl });
        pending.delete(args[0]);
        return "+ok";
      }
      case "extend": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token === args[1]) {
          hold.expires = Date.now() + Number(args[2]);
          return "#1";
        }
        return "#0";
      }
      case "unhold": {
        const hold = holds.get(args[0]);
        if (alive(hold) && hold.token === args[1]) {
          holds.delete(args[0]);
          return "#1";
        }
        return "#0";
      }
      default:
        return "!unknown-command";
    }
  }

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({
        port: server.address().port,
        store,
        holds,
        dropConnections() {
          for (const socket of sockets) socket.destroy();
        },
        close() {
          for (const socket of sockets) socket.destroy();
          return new Promise((done) => server.close(done));
        },
      });
    });
  });
}
