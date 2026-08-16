#!/usr/bin/env bash
set -euo pipefail

cd "${APP_DIR:-/app}"

python3 - <<'PY'
from pathlib import Path

router = Path("lib/phoenix/router.ex")
source = router.read_text()
old_map = "        {module, opts} -> {module, opts, true}"
new_map = "        {plug, opts} -> {plug, opts, true}"
if source.count(old_map) != 1:
    raise SystemExit("expected pipe normalization site was not found exactly once")
source = source.replace(old_map, new_map, 1)

old_docs = '''  Plugs are specified using the atom name of any imported 2-arity function
  which takes a `Plug.Conn` and options and returns a `Plug.Conn`. For
  example, `:require_authenticated_user`.

  Pipelines are defined in the router, see `pipeline/2` for more information.

      pipe_through [:require_authenticated_user, :my_browser_pipeline]

  A module plug may also be given, optionally with a tuple of `{plug, opts}`
  to pass options to it:

      pipe_through [:browser, MyApp.Plugs.Locale, {MyApp.Plugs.Feature, flag: :beta}]
'''
new_docs = '''  Function plugs are specified using the atom name of functions. For example,
  `:require_authenticated_user`.

  Module plugs are specified using the module name. For example,
  `MyAppWeb.UserAuth`.

  And, the plugs can also be given options via `{plug, opts}`. For example,
  `{:require_authenticated_user, opts}`, or `{MyAppWeb.UserAuth, opts}`

  Pipelines are defined in the router, see `pipeline/2` for more information.

  ## Examples

      pipe_through [
        :browser,
        :require_authenticated_user,
        {:trace_user, prefix: :authenticated},
        MyAppWeb.Plugs.Locale,
        {MyAppWeb.Plugs.Feature, flag: :beta}
      ]
'''
if old_docs not in source:
    raise SystemExit("expected pipe_through documentation block was not found")
router.write_text(source.replace(old_docs, new_docs, 1))

test = Path("test/phoenix/router/pipeline_test.exs")
test_source = test.read_text()
old_test = '''  test "pipe_through with module plug and options" do
    defmodule ModulePlugRouter do
      use Phoenix.Router

      defmodule GreetingPlug do
        def init(opts), do: opts

        def call(conn, opts) do
          Plug.Conn.assign(conn, :greeting, Keyword.fetch!(opts, :greeting))
        end
      end

      pipeline :api do
        plug :put_assign, "api"
      end

      scope "/" do
        pipe_through [:api, {GreetingPlug, greeting: "Hey there"}]
        get "/hello", SampleController, :index
      end

      defp put_assign(conn, value) do
        assign(conn, :stack, [value | conn.assigns[:stack] || []])
      end
    end

    conn = call(ModulePlugRouter, :get, "/hello")
    assert conn.assigns[:greeting] == "Hey there"
    assert conn.assigns[:stack] == ["api"]
  end
'''
new_test = '''  test "pipe_through accepts pipelines and all plug forms" do
    defmodule PassThroughRouter do
      use Phoenix.Router

      def push_stack(conn, value) do
        assign(conn, :stack, [value | conn.assigns[:stack] || []])
      end

      def function_plug(conn, opts) do
        PassThroughRouter.push_stack(conn, {:function_plug, opts})
      end

      defmodule ModulePlug do
        def init(opts), do: opts

        def call(conn, opts) do
          PassThroughRouter.push_stack(conn, {:module_plug, opts})
        end
      end

      pipeline :pipeline1 do
        plug :push_stack, :pipeline1
      end

      scope "/" do
        pipe_through [
          :pipeline1,
          :function_plug,
          {:function_plug, []},
          {:function_plug, [:opt1]},
          ModulePlug,
          {ModulePlug, []},
          {ModulePlug, [:opt1]}
        ]

        get "/hello", SampleController, :index
      end
    end

    conn = call(PassThroughRouter, :get, "/hello")

    assert Enum.reverse(conn.assigns[:stack]) == [
             :pipeline1,
             {:function_plug, []},
             {:function_plug, []},
             {:function_plug, [:opt1]},
             {:module_plug, []},
             {:module_plug, []},
             {:module_plug, [:opt1]}
           ]
  end
'''
if old_test not in test_source:
    raise SystemExit("expected focused pipeline test was not found")
test.write_text(test_source.replace(old_test, new_test, 1))
PY
