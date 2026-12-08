Add live, read-only view objects for nodes, edges, and degrees across `Graph`, `DiGraph`, `MultiGraph`, and `MultiDiGraph`.

Expose them through `G.nodes`, `G.edges`, `G.in_edges`, `G.out_edges`, `G.degree`, `G.in_degree`, and `G.out_degree` where those concepts apply, while retaining the existing callable forms and their `data`, `default`, `nbunch`, `weight`, and `keys` options.

Node and edge views must support iteration, membership, length, attribute lookup, and set-like operations where applicable. Degree views must support iteration and per-node lookup. Every view must stay live as its graph is mutated. Preserve compatibility with existing NetworkX algorithms and tests.
