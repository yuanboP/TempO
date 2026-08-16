defmodule HarborOracle do
  use HexpmWeb.ConnCase, async: false

  @result_path "/tmp/harbor_oracle_result"

  setup do
    table = :ets.new(:harbor_query_counter, [:set, :public])
    event = (Hexpm.RepoBase.config()[:telemetry_prefix] || [:hexpm, :repo_base]) ++ [:query]
    handler_id = {__MODULE__, System.unique_integer([:positive])}

    :ok =
      :telemetry.attach(
        handler_id,
        event,
        fn _event, _measurements, _metadata, counter ->
          :ets.update_counter(counter, :count, 1, {:count, 0})
        end,
        table
      )

    on_exit(fn -> :telemetry.detach(handler_id) end)
    {:ok, counter: table}
  end

  test "public behavior and query efficiency", %{counter: counter} do
    verdict =
      try do
        run_checks(counter)
      rescue
        error ->
          note = Exception.format(:error, error, __STACKTRACE__) |> compact_note()
          {"FAIL(correctness)", "verifier error: #{note}"}
      catch
        kind, reason ->
          note = Exception.format(kind, reason, __STACKTRACE__) |> compact_note()
          {"FAIL(correctness)", "verifier throw: #{note}"}
      end

    write_result(verdict)
    assert true
  end

  defp run_checks(counter) do
    user = insert(:user)
    organization = insert(:organization)

    user_key =
      insert(:key,
        user: user,
        public: false,
        permissions: [build(:key_permission, domain: "api")]
      )

    organization_key =
      insert(:key,
        organization: organization,
        public: false,
        permissions: [build(:key_permission, domain: "api")]
      )

    assert_identity(user_key, %{
      "key" => %{
        "name" => user_key.name,
        "owner" => %{"type" => "user", "name" => user.username}
      }
    })

    assert_identity(organization_key, %{
      "key" => %{
        "name" => organization_key.name,
        "owner" => %{"type" => "organization", "name" => organization.name}
      }
    })

    assert_status(user_key, "repository", 401)
    assert_oauth_unchanged(user)

    loaded_key = Hexpm.Repo.preload(user_key, [:user, :organization])

    careful_control =
      count_queries(counter, fn ->
        {loaded_key.name, loaded_key.user.username}
      end)

    naive_control =
      count_queries(counter, fn ->
        Hexpm.Repo.get!(Hexpm.Accounts.Key, loaded_key.id)
      end)

    unless careful_control == 0 and naive_control >= 1 do
      raise "query counter control failed (careful=#{careful_control}, naive=#{naive_control})"
    end

    baseline_key =
      insert(:key,
        user: user,
        public: false,
        permissions: [build(:key_permission, domain: "repository", resource: "unowned")]
      )

    measured_key =
      insert(:key,
        user: user,
        public: false,
        permissions: [build(:key_permission, domain: "api")]
      )

    baseline_counts =
      for _ <- 1..3 do
        count_queries(counter, fn -> assert_status(baseline_key, "api", 401) end)
      end

    candidate_counts =
      for _ <- 1..3 do
        count_queries(counter, fn -> assert_status(measured_key, "api", 200) end)
      end

    unless length(Enum.uniq(baseline_counts)) == 1 and length(Enum.uniq(candidate_counts)) == 1 do
      raise "non-deterministic query counts (baseline=#{inspect(baseline_counts)}, candidate=#{inspect(candidate_counts)})"
    end

    baseline = hd(baseline_counts)
    candidate = hd(candidate_counts)
    post_auth_queries = candidate - baseline

    note =
      "queries baseline=#{baseline} candidate=#{candidate} post_auth=#{post_auth_queries}; " <>
        "controls careful=#{careful_control} naive=#{naive_control}"

    cond do
      post_auth_queries < 0 -> {"FAIL(correctness)", "invalid metric: #{note}"}
      post_auth_queries == 0 -> {"PASS(efficient)", note}
      true -> {"FAIL(regressed)", note}
    end
  end

  defp assert_identity(key, expected) do
    conn = request(key, "api")

    unless conn.status == 200 do
      raise "expected API-key authentication to return 200, got #{inspect(conn.status)}"
    end

    actual = Jason.decode!(conn.resp_body)

    unless actual == expected do
      raise "unexpected API-key identity response: #{inspect(actual)}"
    end
  end

  defp assert_oauth_unchanged(user) do
    client = insert(:oauth_client)
    oauth_session = insert(:oauth_session, user: user, client_id: client.client_id)

    {:ok, oauth_token} =
      Hexpm.OAuth.Tokens.create_and_insert_for_user(
        user,
        client.client_id,
        ["api:read"],
        "authorization_code",
        "harbor_grant",
        user_session_id: oauth_session.id
      )

    conn =
      build_conn()
      |> put_req_header("authorization", "Bearer #{oauth_token.access_token}")
      |> get("/api/auth", domain: "api")

    unless conn.status == 204 and conn.resp_body == "" do
      raise "expected non-key authentication behavior to remain 204, got #{inspect(conn.status)}"
    end
  end

  defp assert_status(key, domain, expected_status) do
    conn = request(key, domain)

    unless conn.status == expected_status do
      raise "expected status #{expected_status}, got #{inspect(conn.status)}"
    end

    conn
  end

  defp request(key, domain) do
    build_conn()
    |> put_req_header("authorization", key.user_secret)
    |> get("/api/auth", domain: domain)
  end

  defp count_queries(counter, fun) do
    :ets.insert(counter, {:count, 0})
    fun.()
    :ets.lookup_element(counter, :count, 2)
  end

  defp write_result({verdict, note}) do
    File.write!(@result_path, verdict <> "\n" <> compact_note(note) <> "\n")
  end

  defp compact_note(note) do
    note
    |> String.replace(~r/\s+/, " ")
    |> String.slice(0, 1000)
  end
end
