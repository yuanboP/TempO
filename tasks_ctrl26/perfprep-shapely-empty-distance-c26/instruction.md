Work in `/app/shapely`.

Update Shapely so that both distance and Hausdorff distance consistently return `NaN` whenever either input geometry is empty, including when Shapely is built against GEOS 3.14 or newer.

Preserve the existing documented behavior for:

- non-empty geometry pairs;
- `None` / missing geometry values;
- scalar `BaseGeometry.distance()` and `BaseGeometry.hausdorff_distance()` calls, including returning a Python `float` for scalar geometry arguments;
- NumPy arrays, broadcasting, and array-valued arguments to those methods and the top-level functions.

Add or update tests as appropriate. Do not change unrelated geometry operations.
