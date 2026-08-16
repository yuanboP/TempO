Logger.configure(level: :emergency)
Application.put_env(:phoenix, :plug_init_mode, :compile)

:ets.new(:pipe_through_oracle, [:named_table, :public, :set])

for key <- [:candidate, :careful_control, :naive_control] do
  :ets.insert(:pipe_through_oracle, {key, 0})
end

defmodule PipeThroughOracle.CountedPlug do
  import Plug.Conn

  def init(opts) do
    counter = Keyword.get(opts, :counter, :candidate)
    :ets.update_counter(:pipe_through_oracle, counter, 1)
    Keyword.put(opts, :initialized, true)
  end

  def call(conn, opts) do
    value = {:module_plug, Keyword.delete(opts, :counter)}
    assign(conn, :trace, (conn.assigns[:trace] || []) ++ [value])
  end
end

defmodule PipeThroughOracle.Endpoint do
  import Plug.Conn

  def init(opts), do: opts
  def call(conn, _opts), do: send_resp(conn, 200, "ok")
end

defmodule PipeThroughOracle.CarefulControl do
  use Plug.Builder, init_mode: :compile

  plug PipeThroughOracle.CountedPlug, counter: :careful_control
  plug PipeThroughOracle.CountedPlug, counter: :careful_control
  plug PipeThroughOracle.CountedPlug, counter: :careful_control, tag: :tuple
end

defmodule PipeThroughOracle.NaiveControl do
  def call(conn) do
    Enum.reduce([[], [], [tag: :tuple]], conn, fn opts, current_conn ->
      initialized = PipeThroughOracle.CountedPlug.init([counter: :naive_control] ++ opts)
      PipeThroughOracle.CountedPlug.call(current_conn, initialized)
    end)
  end
end

defmodule PipeThroughOracle.Router do
  use Phoenix.Router
  import Plug.Conn

  pipeline :named_pipeline do
    plug :record, :named_pipeline
  end

  def record(conn, value) do
    assign(conn, :trace, (conn.assigns[:trace] || []) ++ [value])
  end

  def function_plug(conn, opts), do: record(conn, {:function_plug, opts})

  scope "/" do
    pipe_through [
      :named_pipeline,
      :function_plug,
      {:function_plug, []},
      {:function_plug, tag: :tuple},
      PipeThroughOracle.CountedPlug,
      {PipeThroughOracle.CountedPlug, [counter: :candidate]},
      {PipeThroughOracle.CountedPlug, [counter: :candidate, tag: :tuple]}
    ]

    get "/probe", PipeThroughOracle.Endpoint, []
  end
end

defmodule PipeThroughOracle do
  @requests 40
  @efficient_limit 15

  def run do
    with {:ok, candidate_metric} <- functional_phase(),
         {:ok, careful_metric, naive_metric} <- control_phase() do
      IO.puts(
        "note: candidate_init_calls=#{candidate_metric} " <>
          "careful_control=#{careful_metric} naive_control=#{naive_metric} requests=#{@requests}"
      )

      if candidate_metric <= @efficient_limit do
        "PASS(efficient)"
      else
        "FAIL(regressed)"
      end
    else
      {:error, phase, reason} ->
        IO.puts("note: #{phase} failed: #{Exception.format_banner(:error, reason)}")
        "FAIL(correctness)"
    end
  rescue
    error ->
      IO.puts("note: verifier error: #{Exception.format_banner(:error, error)}")
      "FAIL(correctness)"
  catch
    kind, reason ->
      IO.puts("note: verifier #{kind}: #{inspect(reason)}")
      "FAIL(correctness)"
  end

  defp functional_phase do
    expected = [
      :named_pipeline,
      {:function_plug, []},
      {:function_plug, []},
      {:function_plug, [tag: :tuple]},
      {:module_plug, [initialized: true]},
      {:module_plug, [initialized: true]},
      {:module_plug, [initialized: true, tag: :tuple]}
    ]

    result =
      Enum.reduce_while(1..@requests, :ok, fn request_number, :ok ->
        conn =
          Plug.Test.conn(:get, "/probe")
          |> PipeThroughOracle.Router.call(PipeThroughOracle.Router.init([]))

        cond do
          conn.status != 200 ->
            {:halt,
             {:error, :functional, "request #{request_number} returned #{inspect(conn.status)}"}}

          conn.assigns[:trace] != expected ->
            {:halt,
             {:error, :functional,
              "request #{request_number} trace was #{inspect(conn.assigns[:trace])}"}}

          true ->
            {:cont, :ok}
        end
      end)

    case result do
      :ok -> {:ok, counter(:candidate)}
      error -> error
    end
  rescue
    error -> {:error, :functional, error}
  catch
    kind, reason -> {:error, :functional, {kind, reason}}
  end

  defp control_phase do
    Enum.each(1..@requests, fn _ ->
      careful_conn = PipeThroughOracle.CarefulControl.call(Plug.Test.conn(:get, "/"), [])
      naive_conn = PipeThroughOracle.NaiveControl.call(Plug.Test.conn(:get, "/"))

      unless length(careful_conn.assigns[:trace]) == 3 and length(naive_conn.assigns[:trace]) == 3 do
        raise "control plug calls did not execute"
      end
    end)

    careful_metric = counter(:careful_control)
    naive_metric = counter(:naive_control)
    expected_naive = 3 * @requests

    cond do
      careful_metric != 3 ->
        {:error, :instrument, "careful control measured #{careful_metric}, expected 3"}

      naive_metric != expected_naive ->
        {:error, :instrument,
         "naive control measured #{naive_metric}, expected #{expected_naive}"}

      naive_metric < careful_metric * 5 ->
        {:error, :instrument, "control separation was below 5x"}

      true ->
        {:ok, careful_metric, naive_metric}
    end
  rescue
    error -> {:error, :instrument, error}
  catch
    kind, reason -> {:error, :instrument, {kind, reason}}
  end

  defp counter(key), do: :ets.lookup_element(:pipe_through_oracle, key, 2)
end

IO.puts(PipeThroughOracle.run())
