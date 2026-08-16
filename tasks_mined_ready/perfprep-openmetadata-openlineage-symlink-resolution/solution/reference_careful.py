#!/usr/bin/env python3
import sys
from pathlib import Path

naive = "--naive" in sys.argv
path = Path("ingestion/src/metadata/ingestion/source/pipeline/openlineage/metadata.py")
text = path.read_text()
old = '''        symlinks = data.get("facets", {}).get("symlinks", {}).get("identifiers", [])

        # for some OL events name can be extracted from dataset facet but symlinks is preferred so - if present - we
        # use it instead
        if len(symlinks) > 0:
            try:
                # @todo verify if table can have multiple identifiers pointing at it
                name = symlinks[0]["name"]
            except (KeyError, IndexError):
                raise ValueError("input table name cannot be retrieved from symlinks.identifiers facet.")  # noqa: B904
        else:
            try:
                name = data["name"]
            except KeyError:
                raise ValueError("input table name cannot be retrieved from name attribute.")  # noqa: B904
'''
new = '''        symlinks = data.get("facets", {}).get("symlinks", {}).get("identifiers", [])

        name = None
        if isinstance(symlinks, list):
            for identifier in symlinks:
                if not isinstance(identifier, dict):
                    continue
                identity_type = identifier.get("type")
                namespace = identifier.get("namespace")
                identifier_name = identifier.get("name")
                is_catalog_table = (
                    isinstance(identity_type, str)
                    and identity_type.upper() == "TABLE"
                    and isinstance(namespace, str)
                    and namespace
                )
                is_legacy_identity = identity_type is None and namespace is None
                if (
                    isinstance(identifier_name, str)
                    and identifier_name
                    and (is_catalog_table or is_legacy_identity)
                ):
                    name = identifier_name
                    break
        if name is None:
            name = data.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("input table name cannot be retrieved from symlinks or name attribute.")
'''
assert old in text
text = text.replace(old, new, 1)
marker = '''    @staticmethod
    def _get_topic_details(data: Dict) -> TopicDetails:  # noqa: UP006
'''
cache_setup = "        cache = self._dataset_resolution_cache\n" if not naive else ""
lookup = '''            key = (namespace, name)
            if key in cache:
                table_fqn = cache[key]
            else:
                try:
                    table_details = self._get_table_details({"namespace": namespace, "name": name})
                    table_fqn = self._get_table_fqn(table_details, namespace=namespace)
                except (TypeError, ValueError):
                    table_fqn = None
                cache[key] = table_fqn
''' if not naive else '''            try:
                table_details = self._get_table_details({"namespace": namespace, "name": name})
                table_fqn = self._get_table_fqn(table_details, namespace=namespace)
            except (TypeError, ValueError):
                table_fqn = None
'''
addition = '''    @staticmethod
    def _get_catalog_table_identities(data: Dict) -> List[Tuple[str, str]]:  # noqa: UP006
        identifiers = data.get("facets", {}).get("symlinks", {}).get("identifiers", [])
        result = []
        if isinstance(identifiers, list):
            for identifier in identifiers:
                if not isinstance(identifier, dict):
                    continue
                identity_type = identifier.get("type")
                namespace = identifier.get("namespace")
                name = identifier.get("name")
                if (isinstance(identity_type, str) and identity_type.upper() == "TABLE"
                    and isinstance(namespace, str) and namespace
                    and isinstance(name, str) and name):
                    result.append((namespace, name))
        namespace, name = data.get("namespace"), data.get("name")
        fallback = (namespace, name)
        if isinstance(namespace, str) and namespace and isinstance(name, str) and name and fallback not in result:
            result.append(fallback)
        return result

    def _get_table_fqn_from_dataset(self, data: Dict) -> Optional[str]:  # noqa: UP006, UP045
''' + cache_setup + '''        for namespace, name in self._get_catalog_table_identities(data):
''' + lookup + '''            if table_fqn:
                return table_fqn
        return None

'''
assert marker in text
text = text.replace(marker, addition + marker, 1)
replacements = [
('''            table_fqn = self._get_table_fqn(
                entity_details.table_details,
                namespace=table.get("namespace"),
            )
''', '''            table_fqn = self._get_table_fqn_from_dataset(table)
'''),
('''            output_table_fqn = self._get_table_fqn(
                entity_details.table_details,
                namespace=table.get("namespace"),
            )
''', '''            output_table_fqn = self._get_table_fqn_from_dataset(table)
'''),
('''                    table_fqn = self._get_table_fqn(
                        entity_details.table_details,
                        namespace=entity_data.get("namespace"),
                    )
''', '''                    table_fqn = self._get_table_fqn_from_dataset(entity_data)
''')]
for before, after in replacements:
    assert text.count(before) == 1
    text = text.replace(before, after, 1)
if not naive:
    before = '''        inputs, outputs = pipeline_details.inputs, pipeline_details.outputs

        input_edges: List[LineageNode] = []  # noqa: UP006
'''
    after = '''        inputs, outputs = pipeline_details.inputs, pipeline_details.outputs
        self._dataset_resolution_cache = LRUCache(maxsize=1000)

        input_edges: List[LineageNode] = []  # noqa: UP006
'''
    assert before in text
    text = text.replace(before, after, 1)
path.write_text(text)
