#!/usr/bin/env python3
from pathlib import Path

path = Path("xarray/structure/merge.py")
source = path.read_text()

merge_trees = r'''

def merge_trees(
    trees,
    compat=_COMPAT_DEFAULT,
    join=_JOIN_DEFAULT,
    fill_value=dtypes.NA,
    combine_attrs="override",
):
    """Merge DataTree objects by node path."""
    from xarray.core.dataset import Dataset
    from xarray.core.datatree import DataTree
    from xarray.core.datatree_mapping import _handle_errors_with_path_context

    if fill_value is not dtypes.NA:
        raise NotImplementedError(
            "fill_value is not yet supported for DataTree objects in merge"
        )

    trees = list(trees)
    paths_by_tree = []
    ordered_paths = []
    seen_paths = set()
    for tree in trees:
        paths = {key for key, _ in tree.subtree_with_keys}
        paths_by_tree.append(paths)
        for key in paths:
            if key not in seen_paths:
                seen_paths.add(key)
                ordered_paths.append(key)

    node_lists = defaultdict(list)
    for key in ordered_paths:
        for tree, paths in zip(trees, paths_by_tree, strict=True):
            if key in paths:
                node_lists[key].append(tree[key])

    root_datasets = [node.dataset for node in node_lists.pop(".")]
    root_merge = _handle_errors_with_path_context(".")(merge)
    result = DataTree(
        dataset=root_merge(
            root_datasets,
            compat=compat,
            join=join,
            combine_attrs=combine_attrs,
        )
    )

    def level(item):
        return item[1][0].level

    for key, nodes in sorted(node_lists.items(), key=level):
        datasets = [node.dataset for node in nodes]
        merge_at_path = _handle_errors_with_path_context(key)(merge_core)
        merge_result = merge_at_path(
            datasets,
            compat=compat,
            join=join,
            combine_attrs=combine_attrs,
        )
        for name in list(merge_result.coord_names):
            if not any(name in node._coord_variables for node in nodes):
                del merge_result.variables[name]
                merge_result.coord_names.remove(name)
        for name in list(merge_result.indexes):
            if not any(name in node._node_indexes for node in nodes):
                del merge_result.indexes[name]
        for dim in list(merge_result.dims):
            if not any(dim in node._node_dims for node in nodes):
                del merge_result.dims[dim]
        result[key] = DataTree(dataset=Dataset._construct_direct(**merge_result._asdict()))

    return result
'''

anchor = "\ndef merge(\n"
if anchor not in source:
    raise SystemExit("merge definition anchor not found")
source = source.replace(anchor, merge_trees + anchor, 1)

imports = '''    from xarray.core.coordinates import Coordinates
    from xarray.core.dataarray import DataArray
    from xarray.core.dataset import Dataset

    dict_like_objects = []
'''
dispatch = '''    from xarray.core.coordinates import Coordinates
    from xarray.core.dataarray import DataArray
    from xarray.core.dataset import Dataset
    from xarray.core.datatree import DataTree

    objects = list(objects)
    if any(isinstance(obj, DataTree) for obj in objects):
        if not all(isinstance(obj, DataTree) for obj in objects):
            raise TypeError(
                "merge does not support mixed type arguments when one argument is a DataTree"
            )
        return merge_trees(
            objects,
            compat=compat,
            join=join,
            fill_value=fill_value,
            combine_attrs=combine_attrs,
        )

    dict_like_objects = []
'''
if imports not in source:
    raise SystemExit("merge dispatch anchor not found")
path.write_text(source.replace(imports, dispatch, 1))
