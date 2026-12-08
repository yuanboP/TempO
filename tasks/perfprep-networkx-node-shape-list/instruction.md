# Per-node marker shapes

Update `draw_networkx_nodes` so that `node_shape` accepts a plain Python list containing one valid Matplotlib marker for each node, in `nodelist` order.

Keep the existing behavior for a single scalar `node_shape`, and add regression coverage for the list form.
