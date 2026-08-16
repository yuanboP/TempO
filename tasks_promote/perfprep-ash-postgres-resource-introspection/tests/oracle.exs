defmodule HarborCatalogFixture do
  @tables [
    "active_users",
    "audit_logs",
    "items_1",
    "items_2",
    "items_3",
    "items_4",
    "roles",
    "users",
    "users_roles"
  ]

  def tables, do: @tables

  def column_sql do
    """
    SELECT c.relname, a.attname
    FROM pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
    JOIN pg_catalog.pg_attribute a ON a.attrelid = c.oid
    """
  end

  def rows do
    Enum.flat_map(@tables, fn table ->
      {kind, columns} =
        case table do
          "active_users" -> {"v", [{"id", "uuid", true}]}
          "audit_logs" -> {"r", [{"message", "text", false}]}
          "users_roles" -> {"r", [{"user_id", "uuid", false}, {"role_id", "uuid", false}]}
          "users" -> {"r", [{"id", "uuid", false}, {"roles", "text", true}]}
          _ -> {"r", [{"id", "uuid", false}]}
        end

      Enum.map(columns, fn {column, type, nullable} ->
        [table, "public", column, type, nil, nil, nullable, kind]
      end)
    end)
  end
end

defmodule HarborFakeAdapter do
  def ensure_all_started(_config, _mode), do: {:ok, []}
end

defmodule HarborFakeRepo do
  @counter_key {__MODULE__, :column_scans}

  def config, do: [otp_app: :ash_postgres]
  def __adapter__, do: HarborFakeAdapter
  def min_pg_version, do: "15.0.0"

  def start_link(_opts \\ []) do
    Agent.start_link(fn -> :ok end, name: __MODULE__)
  end

  def stop do
    if Process.whereis(__MODULE__), do: Agent.stop(__MODULE__)
    :ok
  end

  def reset_count, do: :persistent_term.put(@counter_key, 0)
  def count, do: :persistent_term.get(@counter_key, 0)

  def query!(sql, params, _opts \\ []) do
    cond do
      column_query?(sql) ->
        :persistent_term.put(@counter_key, count() + 1)
        rows = HarborCatalogFixture.rows()

        selected =
          case params do
            ["public"] -> rows
            ["public", table] -> Enum.filter(rows, &(hd(&1) == table))
          end

        %Postgrex.Result{rows: selected}

      discovery_query?(sql) ->
        %Postgrex.Result{rows: Enum.map(HarborCatalogFixture.tables(), &[&1])}

      String.contains?(sql, "constraint_type = 'PRIMARY KEY'") ->
        [table, "public"] = params

        rows =
          case table do
            "users_roles" -> [["user_id"], ["role_id"]]
            "audit_logs" -> []
            _ -> [["id"]]
          end

        %Postgrex.Result{rows: rows}

      String.contains?(sql, "WITH constraints AS") ->
        [qualified_table, "public"] = params

        rows =
          case qualified_table do
            "public.users_roles" ->
              [
                ["users_roles_user_id_fkey", "NONE", "NO ACTION", "CASCADE", ["user_id"], ["id"], "users"],
                ["users_roles_role_id_fkey", "NONE", "NO ACTION", "CASCADE", ["role_id"], ["id"], "roles"]
              ]

            _ ->
              []
          end

        %Postgrex.Result{rows: rows}

      String.contains?(sql, "pg_get_constraintdef") ->
        %Postgrex.Result{rows: []}

      String.contains?(sql, "pg_index ix") ->
        %Postgrex.Result{rows: []}

      true ->
        raise "unexpected catalog query params=#{inspect(params)} sql=#{String.slice(sql, 0, 120)}"
    end
  end

  defp column_query?(sql) do
    String.contains?(sql, "FROM pg_catalog.pg_class c") and
      String.contains?(sql, "JOIN pg_catalog.pg_attribute a")
  end

  defp discovery_query?(sql) do
    String.contains?(sql, "FROM pg_catalog.pg_class c") and
      not String.contains?(sql, "JOIN pg_catalog.pg_attribute a")
  end
end

defmodule HarborOracle do
  @threshold 1
  @expected_naive 9
  @expected_careful 1

  def run do
    run_instrument_controls!()
    HarborFakeRepo.reset_count()

    specs =
      AshPostgres.ResourceGenerator.Spec.tables(HarborFakeRepo,
        tables: ["public."],
        include_views: true,
        skip_unknown: true
      )

    specs =
      Enum.map(specs, fn spec ->
        resource =
          spec.table_name
          |> Igniter.Inflex.singularize()
          |> Macro.camelize()
          |> then(&Module.concat(HarborGenerated, &1))

        %{spec | resource: resource}
      end)

    specs =
      AshPostgres.ResourceGenerator.Spec.add_relationships(specs, [],
        skip_many_to_many: false,
        yes: true
      )

    assert_functionality!(specs)
    metric = HarborFakeRepo.count()
    IO.puts("candidate_column_scans=#{metric}")
    IO.puts("threshold=#{@threshold}")

    if metric <= @threshold do
      "PASS(efficient)"
    else
      "FAIL(regressed)"
    end
  end

  defp run_instrument_controls! do
    sql = HarborCatalogFixture.column_sql()

    HarborFakeRepo.reset_count()

    Enum.each(HarborCatalogFixture.tables(), fn table ->
      HarborFakeRepo.query!(sql, ["public", table], log: false)
    end)

    naive = HarborFakeRepo.count()

    HarborFakeRepo.reset_count()
    HarborFakeRepo.query!(sql, ["public"], log: false)
    careful = HarborFakeRepo.count()

    IO.puts("control_naive_column_scans=#{naive}")
    IO.puts("control_careful_column_scans=#{careful}")

    ensure!(naive == @expected_naive, "dead counter: naive control expected #{@expected_naive}, got #{naive}")
    ensure!(careful == @expected_careful, "dead counter: careful control expected #{@expected_careful}, got #{careful}")
    ensure!(naive / @threshold >= 5, "control separation is below 5x")
  end

  defp assert_functionality!(specs) do
    ensure!(length(specs) == 9, "expected all fixture relations to be introspected")

    view = find!(specs, "active_users")
    ensure!(view.kind == :view, "view kind was not retained")
    ensure!(Enum.all?(view.attributes, &(not &1.primary_key?)), "view attributes must not become primary keys")

    no_pk = find!(specs, "audit_logs")
    ensure!(Enum.all?(no_pk.attributes, &(not &1.primary_key?)), "table without primary key was not supported")

    join = find!(specs, "users_roles")
    ensure!(length(join.foreign_keys) == 2, "join table foreign keys were not detected")
    ensure!(Enum.count(join.attributes, & &1.primary_key?) == 2, "join table composite primary key was lost")

    users = find!(specs, "users")
    roles = find!(specs, "roles")

    user_m2m = Enum.find(users.relationships, &(&1.type == :many_to_many))
    role_m2m = Enum.find(roles.relationships, &(&1.type == :many_to_many))

    ensure!(user_m2m != nil and user_m2m.destination == HarborGenerated.Role, "users many-to-many relationship missing")
    ensure!(role_m2m != nil and role_m2m.destination == HarborGenerated.User, "roles many-to-many relationship missing")
    ensure!(user_m2m.through == HarborGenerated.UsersRole, "many-to-many through resource missing")
    ensure!(user_m2m.name == "user_roles", "--yes collision handling was not deterministic")
    ensure!(Enum.any?(users.relationships, &(&1.type == :has_many)), "direct join-resource relationship missing")

    without_m2m = AshPostgres.ResourceGenerator.Spec.add_relationships(clear_relationships(specs), [], skip_many_to_many: true, yes: true)
    ensure!(Enum.all?(without_m2m, fn spec -> Enum.all?(spec.relationships, &(&1.type != :many_to_many)) end), "skip-many-to-many did not suppress synthesized relationships")
  end

  defp clear_relationships(specs), do: Enum.map(specs, &%{&1 | relationships: []})

  defp find!(specs, table) do
    Enum.find(specs, &(&1.table_name == table)) || raise("missing spec for #{table}")
  end

  defp ensure!(true, _message), do: :ok
  defp ensure!(false, message), do: raise(message)
end

verdict =
  try do
    HarborOracle.run()
  rescue
    error ->
      IO.puts("note=#{Exception.format(:error, error, __STACKTRACE__) |> String.replace("\n", " | ")}")
      "FAIL(correctness)"
  catch
    kind, reason ->
      IO.puts("note=#{inspect({kind, reason})}")
      "FAIL(correctness)"
  end

IO.puts(verdict)
