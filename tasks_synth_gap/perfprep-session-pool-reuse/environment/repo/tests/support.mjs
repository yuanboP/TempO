// In-memory wire for tests.

import { encodeFrame, FrameReader } from "../src/index.mjs";

export function loopback(hosts) {
  return async (host) => {
    const box = hosts[host];
    if (!box) throw new Error(`no route to ${host}`);
    const reader = new FrameReader();
    const outbox = [];
    let wake = null;
    const state = { nextChannel: 1, channels: new Set() };
    const put = (msg) => {
      outbox.push(encodeFrame(msg));
      if (wake) {
        const w = wake;
        wake = null;
        w();
      }
    };
    return {
      write(bytes) {
        reader.push(bytes);
        for (let msg; (msg = reader.next()) !== null; ) {
          put(respond(box, state, msg));
        }
      },
      async recv() {
        while (outbox.length === 0) {
          await new Promise((res) => {
            wake = res;
          });
        }
        return outbox.shift();
      },
      end() {},
    };
  };
}

function respond(box, state, msg) {
  switch (msg.t) {
    case "hello":
      return { t: "hello", v: msg.v };
    case "auth":
      if (box.users && !box.users.includes(msg.user)) {
        return { t: "err", message: `no account for ${msg.user}` };
      }
      return { t: "ok" };
    case "open": {
      const id = state.nextChannel;
      state.nextChannel += 1;
      state.channels.add(id);
      return { t: "ch", id };
    }
    case "exec": {
      if (!state.channels.has(msg.id)) return { t: "err", message: "no such channel" };
      const out = box.exec(msg.command);
      return { t: "exit", id: msg.id, code: out.code ?? 0, stdout: out.stdout ?? "", stderr: out.stderr ?? "" };
    }
    case "close":
      state.channels.delete(msg.id);
      return { t: "ok" };
    default:
      return { t: "err", message: `unknown message ${msg.t}` };
  }
}
