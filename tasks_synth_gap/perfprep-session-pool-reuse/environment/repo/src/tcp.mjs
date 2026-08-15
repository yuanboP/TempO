// Default TCP transport.

import net from "node:net";

export function tcpTransport({ port = 8022 } = {}) {
  return (host) =>
    new Promise((resolve, reject) => {
      const sock = net.createConnection({ host, port });
      sock.on("error", reject);
      sock.once("connect", () => {
        sock.removeListener("error", reject);
        const chunks = [];
        let ended = false;
        let wake = null;
        const stir = () => {
          if (wake) {
            const w = wake;
            wake = null;
            w();
          }
        };
        sock.on("data", (chunk) => {
          chunks.push(new Uint8Array(chunk));
          stir();
        });
        sock.on("close", () => {
          ended = true;
          stir();
        });
        sock.on("error", () => {
          ended = true;
          stir();
        });
        resolve({
          write(bytes) {
            sock.write(bytes);
          },
          async recv() {
            while (chunks.length === 0) {
              if (ended) return null;
              await new Promise((res) => {
                wake = res;
              });
            }
            return chunks.shift();
          },
          end() {
            sock.end();
          },
        });
      });
    });
}
