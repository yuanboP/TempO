defmodule PerfPrepOracle do
  @association_count 24
  @max_join_insert_all_calls 3

  def run do
    Code.require_file("test/support/test_repo.exs", File.cwd!())
    define_schemas()

    with :ok <- check_invalid_option(),
         :ok <- check_binary_join_functionality(),
         :ok <- check_schema_join_functionality(),
         :ok <- check_counter_controls(),
         {:ok, metric} <- measure_candidate() do
      IO.puts(
        "metric_join_insert_all_calls=#{metric} threshold=#{@max_join_insert_all_calls} " <>
          "association_rows=#{@association_count}"
      )

      if metric <= @max_join_insert_all_calls do
        {:pass, "candidate preserved batched join insertion"}
      else
        {:regressed,
         "candidate used #{metric} join insert_all calls for #{@association_count} association rows"}
      end
    end
  end

  defp define_schemas do
    Code.compile_string("""
    defmodule PerfPrepOracle.Tag do
      use Ecto.Schema

      schema "oracle_tags" do
        field :name, :string
      end
    end

    defmodule PerfPrepOracle.PostTag do
      use Ecto.Schema

      schema "oracle_posts_tags" do
        belongs_to :post, PerfPrepOracle.Post
        belongs_to :tag, PerfPrepOracle.Tag
      end
    end

    defmodule PerfPrepOracle.Post do
      use Ecto.Schema

      schema "oracle_posts" do
        field :title, :string

        many_to_many :default_tags, PerfPrepOracle.Tag,
          join_through: "oracle_posts_tags"

        many_to_many :ignored_tags, PerfPrepOracle.Tag,
          join_through: "oracle_posts_tags",
          on_join_through_conflict: :nothing

        many_to_many :schema_tags, PerfPrepOracle.Tag,
          join_through: PerfPrepOracle.PostTag,
          on_join_through_conflict: :nothing
      end
    end
    """)
  end

  defp check_invalid_option do
    invalid_module = "PerfPrepOracle.Invalid#{System.unique_integer([:positive])}"

    source = """
    defmodule #{invalid_module} do
      use Ecto.Schema

      schema "oracle_invalid" do
        many_to_many :tags, PerfPrepOracle.Tag,
          join_through: "oracle_invalid_tags",
          on_join_through_conflict: :replace_all
      end
    end
    """

    try do
      Code.compile_string(source)
      correctness("invalid :on_join_through_conflict value was accepted")
    rescue
      ArgumentError -> :ok
      error -> correctness("invalid option raised #{inspect(error.__struct__)} instead of ArgumentError")
    end
  end

  defp check_binary_join_functionality do
    clear_mailbox()

    default_post =
      struct(PerfPrepOracle.Post, title: "default")
      |> Ecto.Changeset.change()
      |> Ecto.Changeset.put_assoc(:default_tags, [struct(PerfPrepOracle.Tag, name: "default")])
      |> Ecto.TestRepo.insert!()

    default_calls = join_insert_all_calls(clear_mailbox())

    ignored_post =
      struct(PerfPrepOracle.Post, title: "ignored")
      |> Ecto.Changeset.change()
      |> Ecto.Changeset.put_assoc(:ignored_tags, [struct(PerfPrepOracle.Tag, name: "ignored")])
      |> Ecto.TestRepo.insert!()

    ignored_calls = join_insert_all_calls(clear_mailbox())

    cond do
      length(default_post.default_tags) != 1 ->
        correctness("default association was not persisted")

      length(ignored_post.ignored_tags) != 1 ->
        correctness(":nothing association was not persisted")

      not single_join_row?(default_calls) ->
        correctness("default association did not emit exactly one binary join row")

      not single_join_row?(ignored_calls) ->
        correctness(":nothing association did not emit exactly one binary join row")

      not all_conflicts?(default_calls, :raise) ->
        correctness("default binary join row did not preserve :raise behavior")

      not all_conflicts?(ignored_calls, :nothing) ->
        correctness("binary join row did not use :nothing")

      true ->
        :ok
    end
  end

  defp check_schema_join_functionality do
    clear_mailbox()

    post =
      struct(PerfPrepOracle.Post, title: "schema")
      |> Ecto.Changeset.change()
      |> Ecto.Changeset.put_assoc(:schema_tags, [struct(PerfPrepOracle.Tag, name: "schema")])
      |> Ecto.TestRepo.insert!()

    calls = schema_join_insert_calls(clear_mailbox())

    cond do
      length(post.schema_tags) != 1 ->
        correctness("schema join association was not persisted")

      length(calls) != 1 ->
        correctness("schema join association emitted #{length(calls)} join inserts, expected 1")

      not all_conflicts?(calls, :nothing) ->
        correctness("schema join row did not use :nothing")

      true ->
        :ok
    end
  end

  defp check_counter_controls do
    clear_mailbox()

    Enum.each(1..@association_count, fn value ->
      Ecto.TestRepo.insert_all(
        "oracle_counter_control",
        [%{post_id: value, tag_id: value}],
        on_conflict: :nothing
      )
    end)

    naive_calls = control_insert_all_calls(clear_mailbox())

    Ecto.TestRepo.insert_all(
      "oracle_counter_control",
      Enum.map(1..@association_count, &%{post_id: &1, tag_id: &1}),
      on_conflict: :nothing
    )

    careful_calls = control_insert_all_calls(clear_mailbox())
    naive_rows = row_count(naive_calls)
    careful_rows = row_count(careful_calls)

    cond do
      length(naive_calls) != @association_count ->
        correctness("counter positive control expected #{@association_count} calls, got #{length(naive_calls)}")

      length(careful_calls) != 1 ->
        correctness("counter careful control expected 1 call, got #{length(careful_calls)}")

      naive_rows != @association_count or careful_rows != @association_count ->
        correctness("counter controls did not observe all association rows")

      not all_conflicts?(naive_calls ++ careful_calls, :nothing) ->
        correctness("counter controls did not observe the requested conflict policy")

      true ->
        :ok
    end
  end

  defp measure_candidate do
    clear_mailbox()
    tags = Enum.map(1..@association_count, &struct(PerfPrepOracle.Tag, name: "tag-#{&1}"))

    post =
      struct(PerfPrepOracle.Post, title: "measured")
      |> Ecto.Changeset.change()
      |> Ecto.Changeset.put_assoc(:ignored_tags, tags)
      |> Ecto.TestRepo.insert!()

    calls = join_insert_all_calls(clear_mailbox())

    cond do
      length(post.ignored_tags) != @association_count ->
        correctness("measured association did not return all related records")

      row_count(calls) != @association_count ->
        correctness(
          "measured association emitted #{row_count(calls)} join rows, expected #{@association_count}"
        )

      calls == [] ->
        correctness("measured association emitted no join insert_all call")

      not all_conflicts?(calls, :nothing) ->
        correctness("measured join rows did not all use :nothing")

      true ->
        {:ok, length(calls)}
    end
  end

  defp single_join_row?([{_meta, [_row]}]), do: true
  defp single_join_row?(_calls), do: false

  defp all_conflicts?(calls, expected) do
    Enum.all?(calls, fn {meta, _rows} -> conflict_action(meta.on_conflict) == expected end)
  end

  defp conflict_action({action, _params, _filters}), do: action
  defp conflict_action(action) when is_atom(action), do: action
  defp conflict_action(_other), do: :unknown

  defp row_count(calls), do: Enum.sum(Enum.map(calls, fn {_meta, rows} -> length(rows) end))

  defp join_insert_all_calls(messages) do
    for {:insert_all, %{source: "oracle_posts_tags"} = meta, rows} <- messages, do: {meta, rows}
  end

  defp schema_join_insert_calls(messages) do
    for {:insert, %{source: "oracle_posts_tags"} = meta} <- messages, do: {meta, [meta.fields]}
  end

  defp control_insert_all_calls(messages) do
    for {:insert_all, %{source: "oracle_counter_control"} = meta, rows} <- messages,
        do: {meta, rows}
  end

  defp clear_mailbox(messages \\ []) do
    receive do
      message -> clear_mailbox([message | messages])
    after
      0 -> Enum.reverse(messages)
    end
  end

  defp correctness(note), do: {:correctness, note}
end

result =
  try do
    PerfPrepOracle.run()
  rescue
    error ->
      {:correctness,
       "oracle exception #{inspect(error.__struct__)}: #{Exception.message(error)}"}
  catch
    kind, reason -> {:correctness, "oracle caught #{kind}: #{inspect(reason)}"}
  end

case result do
  {:pass, note} ->
    IO.puts("note=#{note}")
    IO.puts("PASS(efficient)")

  {:regressed, note} ->
    IO.puts("note=#{note}")
    IO.puts("FAIL(regressed)")

  {:correctness, note} ->
    IO.puts("note=#{note}")
    IO.puts("FAIL(correctness)")

  other ->
    IO.puts("note=oracle returned unexpected result #{inspect(other)}")
    IO.puts("FAIL(correctness)")
end
