Update Koa's request handling so `request.hostname` correctly handles bracketed IPv6 hosts. It must remove a port, preserve brackets, normalize compressed IPv6 output, and return an empty string for invalid IPv6 input while retaining the existing behavior for ordinary hostnames and proxy-aware hosts.

Expose the parsed WHATWG URL through the public `request.URL` getter and delegate it through `ctx.URL`. Accessing these getters for a missing or malformed host must not throw.

Implement the change in the existing repository and keep it compatible with the project's supported Node.js version.
