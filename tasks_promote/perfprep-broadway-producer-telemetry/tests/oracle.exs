defmodule HarborOracle.Pipeline do
  use Broadway

  @impl true
  def handle_message(_processor, %{data: :raise}, _context), do: raise("oracle exception path")
  def handle_message(_processor, message, _context), do: message
end

defmodule HarborOracle do
  @events [
    [:broadway, :processor, :message, :start],
    [:broadway, :processor, :message, :stop],
    [:broadway, :processor, :message, :exception]
  ]
  @message_count 60
  @threshold 5
  @producer {Broadway.DummyProducer, [oracle_marker: "producer-config-v1"]}
  @lookup_mfas [
    {Broadway, :topology, 1},
    {Broadway, :producer_names, 1},
    {Broadway, :all_running, 0},
    {Registry, :lookup, 2},
    {:sys, :get_state, 1},
    {:sys, :get_state, 2},
    {GenServer, :whereis, 1}
  ]

  def run do
    Process.flag(:trap_exit, true)
    Logger.configure(level: :emergency)
    {:ok, _} = Application.ensure_all_started(:broadway)
    pipeline_name = String.to_atom("HarborOraclePipeline#{System.unique_integer([:positive])}")
    handler_id = {__MODULE__, make_ref()}
    owner = self()

    :ok = :telemetry.attach_many(handler_id, @events, fn event, measurements, metadata, recipient ->
      send(recipient, {:oracle_telemetry, event, self(), measurements, metadata})
    end, owner)

    try do
      {:ok, pipeline_pid} = Broadway.start_link(HarborOracle.Pipeline,
        name: pipeline_name,
        producer: [module: @producer, concurrency: 1],
        processors: [default: [concurrency: 1, max_demand: 100]]
      )

      try do
        with :ok <- functional_gate(pipeline_name),
             {:ok, controls} <- validate_instrument(pipeline_name),
             {:ok, actual_count} <- measure_submission(pipeline_name) do
          IO.puts("naive_control_metric=#{controls.naive}")
          IO.puts("careful_control_metric=#{controls.careful}")
          IO.puts("actual_lookup_metric=#{actual_count}")
          IO.puts("threshold=#{@threshold}")
          if actual_count <= @threshold, do: {:pass, actual_count}, else: {:regressed, actual_count}
        else
          {:error, note} -> {:correctness, note}
        end
      after
        if Process.alive?(pipeline_pid), do: GenServer.stop(pipeline_pid, :normal, 5_000)
      end
    after
      :telemetry.detach(handler_id)
      clear_counters()
    end
  end

  defp functional_gate(pipeline_name) do
    normal_ref = push(pipeline_name, [:functional])

    with {:ok, normal_events, normal_ack} <- collect(normal_ref, 2),
         :ok <- assert_event_set(normal_events, [:start, :stop]),
         :ok <- assert_ack(normal_ack, :success),
         :ok <- assert_metadata(normal_events),
         exception_ref = push(pipeline_name, [:raise]),
         {:ok, exception_events, exception_ack} <- collect(exception_ref, 2),
         :ok <- assert_event_set(exception_events, [:start, :exception]),
         :ok <- assert_ack(exception_ack, :failure),
         :ok <- assert_metadata(exception_events) do
      :ok
    else
      {:error, note} -> {:error, note}
    end
  end

  defp validate_instrument(pipeline_name) do
    reset_counters()
    Enum.each(1..@message_count, fn _ -> Broadway.topology(pipeline_name) end)
    naive_counts = read_counts()
    naive_topology = Map.get(naive_counts, {Broadway, :topology, 1}, 0)
    naive_total = total(naive_counts)

    reset_counters()
    Enum.each(1..@message_count, fn _ -> pipeline_name end)
    careful_total = read_counts() |> total()

    cond do
      naive_topology != @message_count ->
        {:error, "cost instrument positive control expected #{@message_count} Broadway.topology/1 calls, observed #{naive_topology}"}
      naive_total < @message_count ->
        {:error, "cost instrument positive control expected at least #{@message_count} lookup calls, observed #{naive_total}"}
      careful_total > @threshold ->
        {:error, "cost instrument careful control expected at most #{@threshold} lookup calls, observed #{careful_total}"}
      naive_total < @threshold * 5 ->
        {:error, "cost instrument margin is below 5x: naive=#{naive_total}, threshold=#{@threshold}"}
      true ->
        {:ok, %{naive: naive_total, careful: careful_total}}
    end
  end

  defp measure_submission(pipeline_name) do
    reset_counters()
    reference = push(pipeline_name, Enum.to_list(1..@message_count))

    with {:ok, events, ack} <- collect(reference, @message_count * 2),
         :ok <- assert_ack(ack, :success),
         :ok <- assert_metadata(events) do
      {:ok, read_counts() |> total()}
    end
  end

  defp reset_counters do
    Enum.each(@lookup_mfas, fn mfa ->
      :erlang.trace_pattern(mfa, false, [:call_count])
      :erlang.trace_pattern(mfa, true, [:call_count])
    end)
  end

  defp read_counts do
    Map.new(@lookup_mfas, fn mfa ->
      count = case :erlang.trace_info(mfa, :call_count) do
        {:call_count, value} when is_integer(value) -> value
        _ -> 0
      end
      {mfa, count}
    end)
  end

  defp clear_counters do
    Enum.each(@lookup_mfas, fn mfa -> :erlang.trace_pattern(mfa, false, [:call_count]) end)
  end

  defp total(counts), do: counts |> Map.values() |> Enum.sum()

  defp push(pipeline_name, data_items) do
    reference = make_ref()
    messages = Enum.map(data_items, fn data ->
      %Broadway.Message{
        data: data,
        acknowledger: Broadway.CallerAcknowledger.init({self(), reference}, :ignored)
      }
    end)
    :ok = Broadway.push_messages(pipeline_name, messages)
    reference
  end

  defp collect(reference, event_count), do: collect(reference, event_count, [], nil)

  defp collect(_reference, event_count, events, ack) when length(events) == event_count and ack != nil do
    {:ok, Enum.reverse(events), ack}
  end

  defp collect(reference, event_count, events, ack) do
    receive do
      {:oracle_telemetry, event, _pid, _measurements, metadata} when event in @events ->
        collect(reference, event_count, [{event, metadata} | events], ack)
      {:ack, ^reference, successful, failed} ->
        collect(reference, event_count, events, {successful, failed})
    after
      10_000 -> {:error, "timed out waiting for telemetry or acknowledgement"}
    end
  end

  defp assert_event_set(events, expected_suffixes) do
    suffixes = Enum.map(events, fn {event, _metadata} -> List.last(event) end)
    if Enum.sort(suffixes) == Enum.sort(expected_suffixes), do: :ok,
      else: {:error, "functional telemetry event set was #{inspect(suffixes)}"}
  end

  defp assert_ack({successful, failed}, :success) do
    if successful != [] and failed == [], do: :ok,
      else: {:error, "expected successful acknowledgement, got successful=#{length(successful)} failed=#{length(failed)}"}
  end

  defp assert_ack({successful, failed}, :failure) do
    if successful == [] and failed != [], do: :ok,
      else: {:error, "expected failed acknowledgement, got successful=#{length(successful)} failed=#{length(failed)}"}
  end

  defp assert_metadata(events) do
    case Enum.find(events, fn {_event, metadata} -> Map.get(metadata, :producer) != @producer end) do
      nil -> :ok
      {event, metadata} ->
        {:error, "#{inspect(event)} metadata has producer=#{inspect(Map.get(metadata, :producer))}"}
    end
  end
end

verdict = try do
  case HarborOracle.run() do
    {:pass, _metric} -> "PASS(efficient)"
    {:regressed, metric} ->
      IO.puts("note=lookup metric #{metric} exceeds threshold 5 after correctness passed")
      "FAIL(regressed)"
    {:correctness, note} ->
      IO.puts("note=#{note}")
      "FAIL(correctness)"
  end
rescue
  error ->
    note = Exception.format(:error, error, __STACKTRACE__) |> String.replace("\n", " | ")
    IO.puts("note=#{note}")
    "FAIL(correctness)"
catch
  kind, reason ->
    note = Exception.format(kind, reason, __STACKTRACE__) |> String.replace("\n", " | ")
    IO.puts("note=#{note}")
    "FAIL(correctness)"
end

IO.puts(verdict)
