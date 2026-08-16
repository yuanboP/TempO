defmodule HarborCostCounter do
  use Agent

  def start_link, do: Agent.start_link(fn -> %{repo: 0, node: 0} end, name: __MODULE__)
  def reset, do: Agent.update(__MODULE__, fn _ -> %{repo: 0, node: 0} end)

  def record(query) do
    Agent.update(__MODULE__, fn counts ->
      counts
      |> Map.update!(:repo, &(&1 + 1))
      |> Map.update!(:node, &(&1 + if(Map.get(query, :limit) == 2, do: 1, else: 0)))
    end)
  end

  def value, do: Agent.get(__MODULE__, & &1)
end

defmodule HarborCountingEts do
  @behaviour Ash.DataLayer
  @section %Spark.Dsl.Section{name: :harbor_counting_ets, schema: []}
  use Spark.Dsl.Extension, sections: [@section]

  defdelegate can?(resource, feature), to: Ash.DataLayer.Ets
  defdelegate resource_to_query(resource, domain), to: Ash.DataLayer.Ets
  defdelegate limit(query, limit, resource), to: Ash.DataLayer.Ets
  defdelegate offset(query, offset, resource), to: Ash.DataLayer.Ets
  defdelegate add_calculations(query, calculations, resource), to: Ash.DataLayer.Ets
  defdelegate add_aggregate(query, aggregate, resource), to: Ash.DataLayer.Ets
  defdelegate set_tenant(resource, query, tenant), to: Ash.DataLayer.Ets
  defdelegate set_context(resource, query, context), to: Ash.DataLayer.Ets
  defdelegate select(query, select, resource), to: Ash.DataLayer.Ets
  defdelegate filter(query, filter, resource), to: Ash.DataLayer.Ets
  defdelegate sort(query, sort, resource), to: Ash.DataLayer.Ets
  defdelegate distinct(query, distinct, resource), to: Ash.DataLayer.Ets
  defdelegate distinct_sort(query, distinct_sort, resource), to: Ash.DataLayer.Ets
  defdelegate run_aggregate_query(query, aggregates, resource), to: Ash.DataLayer.Ets
  defdelegate create(resource, changeset), to: Ash.DataLayer.Ets
  defdelegate destroy(resource, changeset), to: Ash.DataLayer.Ets
  defdelegate update(resource, changeset), to: Ash.DataLayer.Ets
  defdelegate combination_of(combinations, resource, domain), to: Ash.DataLayer.Ets
  defdelegate prefer_lateral_join_for_many_to_many?(), to: Ash.DataLayer.Ets
  defdelegate calculate(resource, expressions, context), to: Ash.DataLayer.Ets
  def functions(_resource), do: []

  def run_query(query, resource) do
    HarborCostCounter.record(query)
    Ash.DataLayer.Ets.run_query(query, resource)
  end
end

defmodule HarborUppercaseFilter do
  def transform(_resource, :eq, value, suffix) when is_binary(value) do
    String.upcase(value) <> suffix
  end
end

defmodule HarborBenchmarkItem do
  use Ash.Resource,
    domain: HarborBenchmarkDomain,
    data_layer: HarborCountingEts,
    extensions: [AshGraphql.Resource]

  graphql do
    type :harbor_benchmark_item

    filter_handlers(
      id: {AshGraphql.Resource.RelayIdFilter, :handle, []},
      code: {HarborUppercaseFilter, :transform, ["-NORMALIZED"]}
    )

    queries do
      list(:harbor_benchmark_items, :read)
    end
  end

  actions do
    defaults([:read, create: [:id, :code, :name]])
  end

  attributes do
    attribute :id, :string do
      primary_key?(true)
      allow_nil?(false)
      public?(true)
    end

    attribute :code, :string do
      allow_nil?(false)
      public?(true)
    end

    attribute :name, :string do
      allow_nil?(false)
      public?(true)
    end
  end
end

defmodule HarborBenchmarkDomain do
  use Ash.Domain, extensions: [AshGraphql.Domain]

  resources do
    resource(HarborBenchmarkItem)
  end
end

defmodule HarborBenchmarkSchema do
  use Absinthe.Schema
  use AshGraphql, domains: [HarborBenchmarkDomain], relay_ids?: true

  query do
  end
end

defmodule HarborOracle do
  @item_count 12
  @repo_threshold 2

  def run do
    outcome =
      try do
        evaluate()
      rescue
        error -> {:correctness, "#{Exception.message(error)}"}
      catch
        kind, value -> {:correctness, "#{kind}: #{inspect(value)}"}
      end

    emit(outcome)
  end

  defp evaluate do
    {:ok, _pid} = HarborCostCounter.start_link()
    seed!()

    relay_ids =
      for index <- 1..@item_count,
          do: Base.encode64("harbor_benchmark_item:item-#{index}")

    with :ok <- check_custom_handler(),
         :ok <- check_unhandled_filter(),
         :ok <- check_relay_functionality(relay_ids),
         :ok <- check_controls(),
         {:ok, counts} <- measure_relay_query(relay_ids) do
      IO.puts("metric_node_resolution_queries=#{counts.node}")
      IO.puts("metric_repo_queries=#{counts.repo}")
      IO.puts("threshold_repo_queries=#{@repo_threshold}")

      if counts.repo <= @repo_threshold and counts.node == 0 do
        :efficient
      else
        :regressed
      end
    else
      {:error, note} -> {:correctness, note}
    end
  end

  defp seed! do
    for index <- 1..@item_count do
      Ash.create!(HarborBenchmarkItem, %{
        id: "item-#{index}",
        code: "CODE-#{index}-NORMALIZED",
        name: "Item #{index}"
      })
    end
  end

  defp check_custom_handler do
    query = "{ harborBenchmarkItems(filter: {code: {eq: \"code-3\"}}) { results { name } } }"

    case Absinthe.run(query, HarborBenchmarkSchema) do
      {:ok, %{data: %{"harborBenchmarkItems" => %{"results" => [%{"name" => "Item 3"}]}}}} ->
        :ok

      other ->
        {:error, "custom filter handler returned unexpected result: #{inspect(other)}"}
    end
  end

  defp check_unhandled_filter do
    query = "{ harborBenchmarkItems(filter: {name: {eq: \"Item 4\"}}) { results { name } } }"

    case Absinthe.run(query, HarborBenchmarkSchema) do
      {:ok, %{data: %{"harborBenchmarkItems" => %{"results" => [%{"name" => "Item 4"}]}}}} ->
        :ok

      other ->
        {:error, "unhandled field filtering changed: #{inspect(other)}"}
    end
  end

  defp check_relay_functionality(relay_ids) do
    invalid = "not-a-relay-id"
    _known_wrong_type = :harbor_other_type
    wrong_type = Base.encode64("harbor_other_type:item-1")

    scalar_query =
      "{ harborBenchmarkItems(filter: {id: {eq: #{inspect(hd(relay_ids))}}}) { results { name } } }"

    scalar_result = Absinthe.run(scalar_query, HarborBenchmarkSchema)

    unchanged? =
      AshGraphql.Resource.RelayIdFilter.handle(HarborBenchmarkItem, :eq, invalid) == invalid and
        AshGraphql.Resource.RelayIdFilter.handle(HarborBenchmarkItem, :eq, wrong_type) == wrong_type

    scalar_ok? =
      match?(
        {:ok, %{data: %{"harborBenchmarkItems" => %{"results" => [%{"name" => "Item 1"}]}}}},
        scalar_result
      )

    if unchanged? and scalar_ok? do
      check_relay_list_functionality(relay_ids)
    else
      {:error, "Relay scalar or invalid-ID behavior is incorrect: #{inspect(scalar_result)}"}
    end
  end

  defp check_relay_list_functionality(relay_ids) do
    case run_relay_query(relay_ids) do
      {:ok, results} ->
        names = results |> Enum.map(& &1["name"]) |> Enum.sort()
        expected = 1..@item_count |> Enum.map(&"Item #{&1}") |> Enum.sort()

        if names == expected and Enum.all?(results, &is_binary(&1["id"])) do
          :ok
        else
          {:error, "Relay ID filter returned the wrong records"}
        end

      {:error, note} ->
        {:error, note}
    end
  end

  defp check_controls do
    HarborCostCounter.reset()
    Enum.each(1..@item_count, &Ash.get!(HarborBenchmarkItem, "item-#{&1}"))
    naive = HarborCostCounter.value()

    HarborCostCounter.reset()

    HarborBenchmarkItem
    |> Ash.Query.filter_input(%{id: %{in: Enum.map(1..@item_count, &"item-#{&1}")}})
    |> Ash.read!()

    careful = HarborCostCounter.value()

    IO.puts("control_naive_node_queries=#{naive.node}")
    IO.puts("control_naive_repo_queries=#{naive.repo}")
    IO.puts("control_careful_node_queries=#{careful.node}")
    IO.puts("control_careful_repo_queries=#{careful.repo}")

    cond do
      naive != %{node: @item_count, repo: @item_count} ->
        {:error, "query counter positive control failed: #{inspect(naive)}"}

      careful.node != 0 or careful.repo > @repo_threshold ->
        {:error, "query counter careful control failed: #{inspect(careful)}"}

      true ->
        :ok
    end
  end

  defp measure_relay_query(relay_ids) do
    HarborCostCounter.reset()

    case run_relay_query(relay_ids) do
      {:ok, _results} -> {:ok, HarborCostCounter.value()}
      {:error, note} -> {:error, note}
    end
  end

  defp run_relay_query(relay_ids) do
    ids = Enum.map_join(relay_ids, ",", &inspect/1)

    query =
      "{ harborBenchmarkItems(filter: {id: {in: [#{ids}]}}) { results { id name } } }"

    case Absinthe.run(query, HarborBenchmarkSchema) do
      {:ok, %{data: %{"harborBenchmarkItems" => %{"results" => results}}}} ->
        {:ok, results}

      other ->
        {:error, "Relay ID filter query failed: #{inspect(other)}"}
    end
  end

  defp emit(:efficient), do: IO.puts("PASS(efficient)")
  defp emit(:regressed), do: IO.puts("FAIL(regressed)")

  defp emit({:correctness, note}) do
    IO.puts("note=#{String.replace(note, "\n", " ")}")
    IO.puts("FAIL(correctness)")
  end
end

HarborOracle.run()
