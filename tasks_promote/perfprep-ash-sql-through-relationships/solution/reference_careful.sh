#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from pathlib import Path

join = Path("lib/join.ex")
text = join.read_text()

old_prefix = """             |> set_join_prefix(query, Map.get(relationship, :through, relationship.destination))
"""
new_prefix = """             |> set_join_prefix(
               query,
               Map.get(relationship, :through) || relationship.destination
             )
"""
if old_prefix not in text:
    raise SystemExit("expected related-query prefix code was not found")
text = text.replace(old_prefix, new_prefix, 1)

old_path = """    relationship_path_to_relationships(relationship.destination, rest, [relationship | acc])
  end
"""
new_path = """    case Map.get(relationship, :through) do
      through when is_list(through) ->
        expanded = relationship_path_to_relationships(resource, through)
        destination = List.last(expanded).destination

        relationship_path_to_relationships(
          destination,
          rest,
          Enum.reverse(expanded) ++ acc
        )

      _ ->
        relationship_path_to_relationships(relationship.destination, rest, [relationship | acc])
    end
  end
"""
if old_path not in text:
    raise SystemExit("expected relationship path code was not found")
join.write_text(text.replace(old_path, new_path, 1))

aggregate = Path("lib/aggregate.ex")
text = aggregate.read_text()
old_aggregate = """              {first_relationship, relationship_path} =
                case path do
"""
new_aggregate = """              expanded_path =
                resource
                |> AshSql.Join.relationship_path_to_relationships(path)
                |> Enum.map(& &1.name)

              {first_relationship, relationship_path} =
                case expanded_path do
"""
if old_aggregate not in text:
    raise SystemExit("expected aggregate relationship path code was not found")
aggregate.write_text(text.replace(old_aggregate, new_aggregate, 1))
PY

MIX_ENV=test mix compile
