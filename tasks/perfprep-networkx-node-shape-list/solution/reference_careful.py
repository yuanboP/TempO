--- a/networkx/drawing/nx_pylab.py
+++ b/networkx/drawing/nx_pylab.py
@@ -450,20 +450,28 @@
         node_color = apply_alpha(node_color, alpha, nodelist, cmap, vmin, vmax)
         alpha = None
 
-    node_collection = ax.scatter(
-        xy[:, 0],
-        xy[:, 1],
-        s=node_size,
-        c=node_color,
-        marker=node_shape,
-        cmap=cmap,
-        vmin=vmin,
-        vmax=vmax,
-        alpha=alpha,
-        linewidths=linewidths,
-        edgecolors=edgecolors,
-        label=label,
-    )
+    if not isinstance(node_shape, np.ndarray) and not isinstance(node_shape, list):
+        node_shape = np.array([node_shape for _ in range(len(nodelist))])
+    elif isinstance(node_shape, list):
+        if len(node_shape) != len(nodelist):
+            raise ValueError("node_shape must have the same length as nodelist")
+        node_shape = np.asarray(node_shape)
+
+    for shape in np.unique(node_shape):
+        node_collection = ax.scatter(
+            xy[node_shape == shape, 0],
+            xy[node_shape == shape, 1],
+            s=node_size,
+            c=node_color,
+            marker=shape,
+            cmap=cmap,
+            vmin=vmin,
+            vmax=vmax,
+            alpha=alpha,
+            linewidths=linewidths,
+            edgecolors=edgecolors,
+            label=label,
+        )
     if hide_ticks:
         ax.tick_params(
             axis="both",
--- a/networkx/drawing/tests/test_pylab.py
+++ b/networkx/drawing/tests/test_pylab.py
@@ -544,6 +544,24 @@
         nx.draw_networkx_nodes(G, pos)
 
 
+def test_draw_networkx_nodes_node_shape_list():
+    G = nx.empty_graph(4)
+    nodelist = [2, 0, 3, 1]
+    pos = {node: (node, node) for node in G}
+    shapes = ["o", "^", "s", "D"]
+    _, ax = plt.subplots()
+
+    nx.draw_networkx_nodes(
+        G,
+        pos,
+        nodelist=nodelist,
+        node_shape=shapes,
+        node_color="red",
+        ax=ax,
+    )
+    assert sum(len(collection.get_offsets()) for collection in ax.collections) == 4
+
+
 # NOTE: parametrizing on marker to test both branches of internal
 # nx.draw_networkx_edges.to_marker_edge function
 @pytest.mark.parametrize("node_shape", ("o", "s"))
