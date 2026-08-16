require Ash.Query


defmodule ThroughOracle.RepoStub do
  def config, do: []
end


defmodule ThroughOracle.Sql do
  use AshSql.Implementation

  def table(resource), do: resource |> Module.split() |> List.last() |> Macro.underscore()
  def schema(_resource), do: nil
  def repo(_resource, _mode), do: ThroughOracle.RepoStub
  def parameterized_type(Ash.Type.Integer, _constraints), do: :integer
  def parameterized_type(Ash.Type.String, _constraints), do: :string
  def parameterized_type(Ash.Type.UUID, _constraints), do: Ecto.UUID
  def parameterized_type(type, _constraints), do: type

  def determine_types(_operator, arguments),
    do: {Enum.map(arguments, fn _ -> :integer end), :boolean}

  def manual_relationship_function, do: :join
  def manual_relationship_subquery_function, do: :subquery
end


defmodule ThroughOracle.Layer do
  @behaviour Ash.DataLayer

  def can?(_resource, _feature), do: true

  def resource_to_query(resource, domain) do
    import Ecto.Query
    from(row in ThroughOracle.Sql.table(resource)) |> Map.put(:__ash_domain__, domain)
  end

  def set_context(resource, query, context),
    do: AshSql.Query.set_context(resource, query, ThroughOracle.Sql, context)

  def filter(query, filter, resource), do: AshSql.Filter.filter(query, filter, resource)
  def sort(query, sort, resource), do: AshSql.Sort.sort(query, sort, resource)
  def distinct_sort(query, _sort, _resource), do: {:ok, query}
  def distinct(query, _fields, _resource), do: {:ok, query}
  def limit(query, _limit, _resource), do: {:ok, query}
  def offset(query, _offset, _resource), do: {:ok, query}
  def select(query, fields, _resource), do: {:ok, put_in(query.__ash_bindings__[:select], fields)}

  def add_aggregates(query, aggregates, resource) do
    AshSql.Aggregate.add_aggregates(
      query,
      aggregates,
      resource,
      true,
      query.__ash_bindings__.root_binding
    )
  end

  def add_aggregate(query, aggregate, resource),
    do: add_aggregates(query, [aggregate], resource)

  def return_query(query, resource), do: AshSql.Query.return_query(query, resource)
end


defmodule ThroughOracle.Domain do
  use Ash.Domain, validate_config_inclusion?: false

  resources do
    resource(ThroughOracle.Parent)
    resource(ThroughOracle.Child)
    resource(ThroughOracle.Grandchild)
  end
end


defmodule ThroughOracle.Grandchild do
  use Ash.Resource, domain: ThroughOracle.Domain, data_layer: ThroughOracle.Layer

  attributes do
    integer_primary_key(:id)
    attribute(:child_id, :integer, public?: true)
    attribute(:score, :integer, public?: true)
  end

  actions do
    defaults([:read])
  end
end


defmodule ThroughOracle.Child do
  use Ash.Resource, domain: ThroughOracle.Domain, data_layer: ThroughOracle.Layer

  attributes do
    integer_primary_key(:id)
    attribute(:parent_id, :integer, public?: true)
  end

  relationships do
    has_many :grandchildren, ThroughOracle.Grandchild do
      source_attribute(:id)
      destination_attribute(:child_id)
      public?(true)
    end
  end

  actions do
    defaults([:read])
  end
end


defmodule ThroughOracle.Parent do
  use Ash.Resource, domain: ThroughOracle.Domain, data_layer: ThroughOracle.Layer

  attributes do
    integer_primary_key(:id)
    attribute(:name, :string, public?: true)
  end

  relationships do
    has_many :children, ThroughOracle.Child do
      source_attribute(:id)
      destination_attribute(:parent_id)
      public?(true)
    end

    has_one :featured_child, ThroughOracle.Child do
      source_attribute(:id)
      destination_attribute(:parent_id)
      public?(true)
    end

    has_many :descendants, ThroughOracle.Grandchild do
      through([:children, :grandchildren])
      public?(true)
    end

    has_one :featured_descendant, ThroughOracle.Grandchild do
      through([:featured_child, :grandchildren])
      public?(true)
    end
  end

  aggregates do
    count(:descendant_count, :descendants, public?: true)
  end

  actions do
    defaults([:read])
  end
end


defmodule ThroughOracle.Runner do
  @rounds 25
  @efficient_join_limit 4

  def run do
    verify_many_filter!()
    verify_one_filter!()
    verify_nested_join!()
    verify_aggregate!()
    joins = measure_repeated_filter!()

    cond do
      joins <= @efficient_join_limit ->
        {:pass,
         "functional checks passed; repeated_filter_rounds=#{@rounds}; joins=#{joins}; efficient_limit=#{@efficient_join_limit}"}

      true ->
        {:regressed,
         "functional checks passed; repeated_filter_rounds=#{@rounds}; joins=#{joins}; efficient_limit=#{@efficient_join_limit}"}
    end
  catch
    {:correctness, note} -> {:correctness, note}
  end

  defp verify_many_filter! do
    ash_query = Ash.Query.filter(ThroughOracle.Parent, descendants.score > 10)
    ensure!(ash_query.valid?, "through has_many filter was rejected: #{inspect(ash_query.errors)}")
    ecto_query = compile!(ash_query, "through has_many filter")
    ensure!(ecto_query.wheres != [], "through has_many filter produced no predicate")
    ensure_synonymous_binding!(ecto_query, [:descendants])
  end

  defp verify_one_filter! do
    ash_query = Ash.Query.filter(ThroughOracle.Parent, featured_descendant.score > 10)
    ensure!(ash_query.valid?, "through has_one filter was rejected: #{inspect(ash_query.errors)}")
    ecto_query = compile!(ash_query, "through has_one filter")
    ensure!(ecto_query.wheres != [], "through has_one filter produced no predicate")
    ensure_synonymous_binding!(ecto_query, [:featured_descendant])
  end

  defp verify_nested_join! do
    ash_query = Ash.Query.filter(ThroughOracle.Parent, children.grandchildren.score > 10)
    ensure!(ash_query.valid?, "ordinary nested relationship filter was rejected: #{inspect(ash_query.errors)}")
    ecto_query = compile!(ash_query, "ordinary nested relationship filter")
    ensure!(length(ecto_query.joins) >= 2, "ordinary nested relationship path was not joined")
    ensure_synonymous_binding!(ecto_query, [:children, :grandchildren])
  end

  defp verify_aggregate! do
    ash_query = Ash.Query.load(ThroughOracle.Parent, :descendant_count)
    ensure!(ash_query.valid?, "through aggregate was rejected: #{inspect(ash_query.errors)}")
    ecto_query = compile!(ash_query, "through aggregate")
    definitions = ecto_query.__ash_bindings__.aggregate_defs
    ensure!(Map.has_key?(definitions, :descendant_count), "through aggregate was not compiled")
    ensure!(not is_nil(ecto_query.select), "through aggregate produced no select")
  end

  defp measure_repeated_filter! do
    ash_query = Ash.Query.filter(ThroughOracle.Parent, descendants.score > 10)
    initial = compile!(ash_query, "metric filter")

    measured =
      Enum.reduce(2..@rounds, initial, fn _, query ->
        case AshSql.Filter.filter(query, ash_query.filter, ThroughOracle.Parent) do
          {:ok, next} -> next
          {:error, error} -> fail!("repeated public filter failed: #{inspect(error)}")
        end
      end)

    length(measured.joins)
  end

  defp ensure_synonymous_binding!(query, requested_path) do
    found? =
      Enum.any?(query.__ash_bindings__.bindings, fn
        {_index, %{path: path, source: source, type: type}} when type in [:left, :inner] ->
          Ash.Resource.Info.synonymous_relationship_paths?(
            ThroughOracle.Parent,
            path,
            requested_path,
            source
          )

        _ ->
          false
      end)

    ensure!(found?, "compiled query has no binding for #{inspect(requested_path)}")
  end

  defp compile!(query, label) do
    case Ash.Query.data_layer_query(query) do
      {:ok, ecto_query} -> ecto_query
      {:error, error} -> fail!("#{label} failed: #{inspect(error)}")
    end
  end

  defp ensure!(true, _message), do: :ok
  defp ensure!(false, message), do: fail!(message)
  defp fail!(message), do: throw({:correctness, message})
end

result =
  try do
    {:ok, supervisor} = Task.Supervisor.start_link()
    task = Task.Supervisor.async_nolink(supervisor, fn -> ThroughOracle.Runner.run() end)

    task_result =
      case Task.yield(task, 300_000) || Task.shutdown(task, :brutal_kill) do
        {:ok, value} -> value
        {:exit, reason} -> {:correctness, "oracle task exited: #{inspect(reason)}"}
        nil -> {:correctness, "oracle timed out"}
      end

    Supervisor.stop(supervisor)
    task_result
  rescue
    error -> {:correctness, Exception.format(:error, error, __STACKTRACE__)}
  catch
    {:correctness, note} -> {:correctness, note}
    kind, reason -> {:correctness, Exception.format(kind, reason, __STACKTRACE__)}
  end

case result do
  {:pass, note} ->
    IO.puts("note=#{note}")
    IO.puts("PASS(efficient)")

  {:regressed, note} ->
    IO.puts("note=#{note}")
    IO.puts("FAIL(regressed)")

  {:correctness, note} ->
    IO.puts("note=#{String.replace(to_string(note), "\n", " | ")}")
    IO.puts("FAIL(correctness)")
end
