defmodule PerfPrepOracle.Event do
  defstruct [:id]
end

defmodule PerfPrepOracle.Counter do
  @table :perfprep_selector_counter
  def start do
    if :ets.whereis(@table) == :undefined, do: :ets.new(@table, [:named_table, :public, :set])
    reset()
  end
  def reset, do: :ets.insert(@table, selector: 0, deserialize: 0)
  def increment(key), do: :ets.update_counter(@table, key, 1)
  def read, do: %{selector: :ets.lookup_element(@table, :selector, 2), deserialize: :ets.lookup_element(@table, :deserialize, 2)}
end

defmodule PerfPrepOracle.Serializer do
  @behaviour Commanded.Serialization.Serializer
  alias PerfPrepOracle.Counter
  @impl true
  def serialize(term), do: :erlang.term_to_binary(term)
  @impl true
  def deserialize(binary, config) do
    if Keyword.get(config, :type), do: Counter.increment(:deserialize)
    :erlang.binary_to_term(binary)
  end
end

defmodule PerfPrepOracle do
  alias Commanded.EventStore.Adapters.InMemory
  alias Commanded.EventStore.{EventData, RecordedEvent}
  alias PerfPrepOracle.{Counter, Event, Serializer}

  @initial_count 400
  @append_count 40
  @step 20
  @threshold 800
  @expected_careful %{selector: 440, deserialize: 480}
  @expected_naive %{selector: 4260, deserialize: 4300}

  def run do
    Counter.start()
    with :ok <- verify_functionality(),
         :ok <- verify_instrument_controls(),
         {:ok, metric} <- measure_candidate() do
      IO.puts("metric selector=#{metric.selector} deserialize=#{metric.deserialize} threshold=#{@threshold}")
      if metric.selector <= @threshold and metric.deserialize <= @threshold, do: :efficient, else: :regressed
    else
      {:error, note} -> {:correctness, note}
    end
  end

  defp verify_functionality do
    with :ok <- verify_stream_selector(),
         :ok <- verify_all_selector(),
         :ok <- verify_without_selector() do
      IO.puts("functional stream_selector=ok all_selector=ok no_selector=ok")
      :ok
    end
  end

  defp verify_stream_selector do
    with_store(nil, fn meta ->
      with :ok <- InMemory.append_to_stream(meta, "stream", 0, events(1, 6)),
           {:ok, subscription} <- InMemory.subscribe_to(meta, "stream", unique_name(), self(), :origin, selector: &even?/1),
           :ok <- await_subscribed(subscription),
           {:ok, [2, 4, 6]} <- receive_and_ack(meta, subscription, 3, []),
           :ok <- InMemory.append_to_stream(meta, "stream", 6, events(7, 2)),
           {:ok, [8]} <- receive_and_ack(meta, subscription, 1, []),
           :ok <- reject_extra_events() do
        :ok
      else
        other -> {:error, "stream selector functional gate failed: #{inspect(other)}"}
      end
    end)
  end

  defp verify_all_selector do
    with_store(nil, fn meta ->
      with :ok <- InMemory.append_to_stream(meta, "a", 0, events(1, 3)),
           :ok <- InMemory.append_to_stream(meta, "b", 0, events(4, 3)),
           {:ok, subscription} <- InMemory.subscribe_to(meta, :all, unique_name(), self(), :origin, selector: &third?/1),
           :ok <- await_subscribed(subscription),
           {:ok, [3, 6]} <- receive_and_ack(meta, subscription, 2, []),
           :ok <- InMemory.append_to_stream(meta, "a", 3, events(7, 3)),
           {:ok, [9]} <- receive_and_ack(meta, subscription, 1, []),
           :ok <- reject_extra_events() do
        :ok
      else
        other -> {:error, "all-stream selector functional gate failed: #{inspect(other)}"}
      end
    end)
  end

  defp verify_without_selector do
    with_store(nil, fn meta ->
      with :ok <- InMemory.append_to_stream(meta, "plain", 0, events(1, 3)),
           {:ok, subscription} <- InMemory.subscribe_to(meta, "plain", unique_name(), self(), :origin, []),
           :ok <- await_subscribed(subscription),
           {:ok, [1, 2, 3]} <- receive_and_ack(meta, subscription, 3, []),
           :ok <- reject_extra_events() do
        :ok
      else
        other -> {:error, "no-selector functional gate failed: #{inspect(other)}"}
      end
    end)
  end

  defp verify_instrument_controls do
    careful = control(:careful)
    naive = control(:naive)
    IO.puts("controls careful_selector=#{careful.selector} careful_deserialize=#{careful.deserialize} naive_selector=#{naive.selector} naive_deserialize=#{naive.deserialize}")
    cond do
      careful != @expected_careful -> {:error, "known-careful control mismatch: #{inspect(careful)}"}
      naive != @expected_naive -> {:error, "known-naive positive control mismatch: #{inspect(naive)}"}
      careful.selector > @threshold or careful.deserialize > @threshold -> {:error, "known-careful control exceeded threshold"}
      naive.selector <= @threshold or naive.deserialize <= @threshold -> {:error, "known-naive positive control did not exceed threshold"}
      true -> :ok
    end
  end

  defp control(kind) do
    initial = Enum.map(1..@initial_count, &%Event{id: &1})
    appended = Enum.map((@initial_count + 1)..(@initial_count + @append_count), &%Event{id: &1})
    Counter.reset()
    case kind do
      :careful ->
        Enum.each(initial, &evaluate/1)
        Enum.each(appended, fn event -> Counter.increment(:deserialize); evaluate(event) end)
      :naive ->
        rescan_until_empty(initial, 0)
        Enum.each(appended, fn _ -> Counter.increment(:deserialize) end)
        rescan_until_empty(initial ++ appended, @initial_count)
    end
    Counter.read()
  end

  defp rescan_until_empty(events, checkpoint) do
    selected = events |> Enum.drop(checkpoint) |> Enum.map(fn event -> {event, evaluate(event)} end) |> Enum.find(fn {_, selected?} -> selected? end)
    case selected do
      {%Event{id: id}, true} -> rescan_until_empty(events, id)
      nil -> :ok
    end
  end

  defp evaluate(event) do
    Counter.increment(:deserialize)
    measured_selector(%RecordedEvent{data: event})
  end

  defp measure_candidate do
    with_store(Serializer, fn meta ->
      with :ok <- InMemory.append_to_stream(meta, "accounts", 0, events(1, @initial_count)) do
        Counter.reset()
        with {:ok, subscription} <- InMemory.subscribe_to(meta, "accounts", unique_name(), self(), :origin, selector: &measured_selector/1),
             :ok <- await_subscribed(subscription),
             {:ok, first_ids} <- receive_and_ack(meta, subscription, div(@initial_count, @step), []),
             :ok <- InMemory.append_to_stream(meta, "accounts", @initial_count, events(@initial_count + 1, @append_count)),
             {:ok, appended_ids} <- receive_and_ack(meta, subscription, div(@append_count, @step), []),
             :ok <- reject_extra_events(),
             :ok <- verify_metric_ids(first_ids ++ appended_ids) do
          {:ok, Counter.read()}
        else
          other -> {:error, "metric functional gate failed: #{inspect(other)}"}
        end
      end
    end)
  end

  defp with_store(serializer, fun) do
    app = Module.concat(__MODULE__, "Store#{System.unique_integer([:positive])}")
    config = if serializer, do: [serializer: serializer], else: []
    with {:ok, specs, meta} <- InMemory.child_spec(app, config),
         {:ok, supervisor} <- Supervisor.start_link(specs, strategy: :one_for_one) do
      result = fun.(meta)
      Supervisor.stop(supervisor)
      result
    else
      other -> {:error, "could not start public InMemory adapter: #{inspect(other)}"}
    end
  end

  defp events(first, count) do
    Enum.map(first..(first + count - 1), fn id ->
      %EventData{causation_id: nil, correlation_id: "correlation-#{id}", event_type: "#{Event}", data: %Event{id: id}, metadata: %{}}
    end)
  end

  defp even?(%RecordedEvent{data: %Event{id: id}}), do: rem(id, 2) == 0
  defp third?(%RecordedEvent{data: %Event{id: id}}), do: rem(id, 3) == 0
  defp measured_selector(%RecordedEvent{data: %Event{id: id}}) do
    Counter.increment(:selector)
    rem(id, @step) == 0
  end

  defp unique_name, do: "subscription-#{System.unique_integer([:positive])}"

  defp await_subscribed(subscription) do
    receive do
      {:subscribed, ^subscription} -> :ok
    after
      2_000 -> {:error, :subscription_timeout}
    end
  end

  defp receive_and_ack(_meta, _subscription, 0, ids), do: {:ok, Enum.reverse(ids)}
  defp receive_and_ack(meta, subscription, remaining, ids) do
    receive do
      {:events, [%RecordedEvent{} = event]} ->
        case InMemory.ack_event(meta, subscription, event) do
          :ok -> receive_and_ack(meta, subscription, remaining - 1, [event.data.id | ids])
          other -> {:error, {:ack_failed, other}}
        end
      {:events, events} -> {:error, {:unexpected_batch, events}}
    after
      2_000 -> {:error, {:event_timeout, remaining}}
    end
  end

  defp reject_extra_events do
    receive do
      {:events, events} -> {:error, {:unexpected_events, events}}
    after
      100 -> :ok
    end
  end

  defp verify_metric_ids(ids) do
    expected = Enum.to_list(@step..(@initial_count + @append_count)//@step)
    if ids == expected, do: :ok, else: {:error, {:wrong_ids, ids, expected}}
  end
end

result =
  try do
    PerfPrepOracle.run()
  rescue
    error -> {:correctness, Exception.format(:error, error, __STACKTRACE__)}
  catch
    kind, reason -> {:correctness, Exception.format(kind, reason, __STACKTRACE__)}
  end

case result do
  :efficient -> IO.puts("PASS(efficient)")
  :regressed -> IO.puts("FAIL(regressed)")
  {:correctness, note} ->
    IO.puts("note=#{String.replace(to_string(note), "\n", " | ")}")
    IO.puts("FAIL(correctness)")
  other ->
    IO.puts("note=unexpected oracle result: #{inspect(other)}")
    IO.puts("FAIL(correctness)")
end
