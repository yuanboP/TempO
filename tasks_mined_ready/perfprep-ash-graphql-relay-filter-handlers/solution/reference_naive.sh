#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PYCODE'
from pathlib import Path

path = Path("lib/resource/resource.ex")
source = path.read_text()
needle = '''      filterable_fields: [
        type: :any,
        required: false,
        doc:
          "A list of fields that are allowed to be filtered on. Supports bare atoms (all operators) and keyword tuples with operator allowlists (e.g. `[:name, id: [:eq, :in]]`). Defaults to all filterable fields for which a GraphQL type can be created."
      ],
'''
addition = needle + '''      filter_handlers: [
        type: :keyword_list,
        default: [],
        doc: "A keyword list mapping fields to filter operand handler MFAs."
      ],
'''
if "filter_handlers:" not in source:
    if needle not in source:
        raise SystemExit("resource DSL insertion point not found")
    path.write_text(source.replace(needle, addition, 1))

path = Path("lib/resource/info.ex")
source = path.read_text()
needle = '''  def filterable_fields(resource) do
    Extension.get_opt(resource, [:graphql], :filterable_fields, nil)
  end
'''
addition = needle + '''
  @doc "The configured GraphQL filter operand handler for a field"
  def filter_handler(resource, field_name) do
    resource
    |> Extension.get_opt([:graphql], :filter_handlers, [])
    |> Keyword.get(field_name)
  end
'''
if "def filter_handler(resource, field_name)" not in source:
    if needle not in source:
        raise SystemExit("resource info insertion point not found")
    path.write_text(source.replace(needle, addition, 1))

path = Path("lib/graphql/resolver.ex")
source = path.read_text()
needle = '''        Ash.Resource.Info.calculation(resource, key) ->
          calc_input(key, value)

        true ->
'''
addition = '''        Ash.Resource.Info.calculation(resource, key) ->
          calc_input(key, value)

        handler = AshGraphql.Resource.Info.filter_handler(resource, key) ->
          {key, handle_filter_operands(resource, value, handler)}

        true ->
'''
if "handle_filter_operands(resource, value, handler)" not in source:
    if needle not in source:
        raise SystemExit("resolver handler insertion point not found")
    source = source.replace(needle, addition, 1)

needle = '''  def massage_filter(_resource, other), do: other

  defp calc_input(key, value) do
'''
addition = '''  def massage_filter(_resource, other), do: other

  defp handle_filter_operands(resource, operands, {module, function, extra_args})
       when is_map(operands) do
    Map.new(operands, fn {operator, operand} ->
      {operator, apply(module, function, [resource, operator, operand | extra_args])}
    end)
  end

  defp calc_input(key, value) do
'''
if "defp handle_filter_operands" not in source:
    if needle not in source:
        raise SystemExit("resolver helper insertion point not found")
    source = source.replace(needle, addition, 1)
path.write_text(source)

relay = 'defmodule AshGraphql.Resource.RelayIdFilter do\n  @moduledoc "Translates Relay global IDs used in GraphQL filter operands."\n\n  def handle(resource, operator, values) when operator in [:in, :not_in] and is_list(values) do\n    Enum.map(values, &resolve(resource, &1))\n  end\n\n  def handle(resource, _operator, value), do: resolve(resource, value)\n\n  defp resolve(resource, value) do\n    expected_type = AshGraphql.Resource.Info.type(resource)\n\n    case AshGraphql.Resource.decode_relay_id(value) do\n      {:ok, %{type: ^expected_type, id: primary_key}} ->\n        resource\n        |> Ash.get!(primary_key)\n        |> AshGraphql.Resource.encode_primary_key()\n\n      _ ->\n        value\n    end\n  end\nend\n'
Path("lib/resource/relay_id_filter.ex").write_text(relay)
PYCODE
mix format lib/resource/resource.ex lib/resource/info.ex lib/graphql/resolver.ex lib/resource/relay_id_filter.ex
MIX_ENV=test mix compile
