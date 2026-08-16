defmodule LivebookWeb.PerfPrepAppsFolderOracleTest do
  use LivebookWeb.ConnCase, async: false

  import Phoenix.LiveViewTest

  alias Livebook.App
  alias Livebook.Apps
  alias Livebook.Hubs
  alias Livebook.Notebook
  alias Livebook.Teams.AppFolder

  setup do
    Apps.subscribe()
    Livebook.Teams.Broadcasts.subscribe([:app_folders])

    hub = Livebook.HubHelpers.offline_hub()
    folder_one = %AppFolder{id: "oracle-folder-one", name: "Oracle Folder One", hub_id: hub.id}
    folder_two = %AppFolder{id: "oracle-folder-two", name: "Oracle Folder Two", hub_id: hub.id}

    client_pid = Hubs.TeamClient.get_pid(hub.id)
    send(client_pid, {:event, :app_folder_created, folder_one})
    send(client_pid, {:event, :app_folder_created, folder_two})

    assert_receive {:app_folder_created, ^folder_one}
    assert_receive {:app_folder_created, ^folder_two}

    on_exit(fn ->
      send(client_pid, {:event, :app_folder_deleted, folder_one})
      send(client_pid, {:event, :app_folder_deleted, folder_two})
    end)

    {:ok, folder_one: folder_one, folder_two: folder_two, hub: hub}
  end

  test "folder permalinks filter correctly without repeated document requests",
       %{conn: conn, folder_one: folder_one, folder_two: folder_two, hub: hub} do
    apps = [
      app_one =
        deploy_fixture_app("oracle-folder-one-app", "Oracle Folder One App", hub, folder_one.id),
      app_two =
        deploy_fixture_app("oracle-folder-two-app", "Oracle Folder Two App", hub, folder_two.id),
      ungrouped_app = deploy_fixture_app("oracle-ungrouped-app", "Oracle Ungrouped App", hub, nil)
    ]

    {:ok, all_view, _html} = live(conn, "/apps")
    Enum.each(apps, &assert_app(all_view, &1))

    assert has_element?(
             all_view,
             "##{app_one.folder_id}-permalink[href='/apps?folder=#{folder_one.id}']"
           )

    assert has_element?(
             all_view,
             "##{app_two.folder_id}-permalink[href='/apps?folder=#{folder_two.id}']"
           )

    assert has_element?(
             all_view,
             "##{ungrouped_app.folder_id}-permalink[href='/apps?folder=ungrouped']"
           )

    {:ok, folder_view, _html} = live(conn, "/apps?folder=#{folder_two.id}")
    assert_app(folder_view, app_two)
    refute_app(folder_view, app_one)
    refute_app(folder_view, ungrouped_app)
    assert has_element?(folder_view, "#all-app-folders[href='/apps']")

    render_keyup(folder_view, "search", %{value: app_two.slug})
    assert_app(folder_view, app_two)
    render_keyup(folder_view, "search", %{value: app_one.title})
    Enum.each(apps, &refute_app(folder_view, &1))

    {:ok, ungrouped_view, _html} = live(conn, "/apps?folder=ungrouped")
    assert_app(ungrouped_view, ungrouped_app)
    refute_app(ungrouped_view, app_one)
    refute_app(ungrouped_view, app_two)

    assert known_naive_control(conn, folder_one.id) == 1
    assert known_careful_control(conn, folder_one.id) == 0

    {view, cost} = select_folder(all_view, conn, folder_one.id)
    assert_app(view, app_one)
    refute_app(view, app_two)
    refute_app(view, ungrouped_app)

    {view, added_cost} = follow_link(view, conn, "#all-app-folders", "/apps")
    cost = cost + added_cost
    Enum.each(apps, &assert_app(view, &1))

    {view, added_cost} =
      follow_link(
        view,
        conn,
        "##{app_two.folder_id}-permalink",
        "/apps?folder=#{folder_two.id}"
      )

    cost = cost + added_cost
    assert_app(view, app_two)

    {_, cost} =
      Enum.reduce(1..3, {view, cost}, fn _, {view, cost} ->
        {view, added_cost} = select_folder(view, conn, folder_one.id)
        assert_app(view, app_one)
        cost = cost + added_cost

        {view, added_cost} = follow_link(view, conn, "#all-app-folders", "/apps")
        Enum.each(apps, &assert_app(view, &1))
        cost = cost + added_cost

        {view, added_cost} =
          follow_link(
            view,
            conn,
            "##{app_two.folder_id}-permalink",
            "/apps?folder=#{folder_two.id}"
          )

        assert_app(view, app_two)
        {view, cost + added_cost}
      end)

    assert cost in 0..12
    File.write!(System.fetch_env!("ORACLE_METRIC_FILE"), Integer.to_string(cost))
  end

  defp deploy_fixture_app(slug, title, hub, app_folder_id) do
    app_settings = %{
      Notebook.AppSettings.new()
      | slug: slug,
        access_type: :public,
        password: nil,
        app_folder_id: app_folder_id
    }

    notebook = %{Notebook.new() | name: title, hub_id: hub.id, app_settings: app_settings}

    app_spec = %Apps.TeamsAppSpec{
      slug: slug,
      version: "1",
      hub_id: hub.id,
      app_deployment_id: "fixture-#{slug}",
      app_folder_id: app_folder_id
    }

    files_tmp_path = Apps.generate_files_tmp_path(slug)
    File.mkdir_p!(files_tmp_path)

    deployment_bundle = %{
      notebook: notebook,
      files_tmp_path: files_tmp_path,
      app_spec: app_spec,
      permanent: false,
      warnings: [],
      deployed_by: nil
    }

    {:ok, pid} =
      DynamicSupervisor.start_child(
        Livebook.AppSupervisor,
        {App, deployment_bundle: deployment_bundle}
      )

    assert_receive {:app_created, %{pid: ^pid, slug: ^slug}}

    on_exit(fn ->
      if Process.alive?(pid), do: App.close(pid)
    end)

    %{
      slug: slug,
      title: title,
      folder_id: "app-folder-#{app_folder_id || "ungrouped"}",
      folder_name: if(app_folder_id, do: folder_name(app_folder_id), else: "No folder")
    }
  end

  defp folder_name("oracle-folder-one"), do: "Oracle Folder One"
  defp folder_name("oracle-folder-two"), do: "Oracle Folder Two"

  defp select_folder(view, conn, folder_id) do
    path = "/apps?folder=#{folder_id}"

    result =
      view
      |> element("#select-app-folder-form")
      |> render_change(%{app_folder: folder_id})

    case result do
      html when is_binary(html) ->
        assert_patch(view, path)
        {view, 0}

      {:error, {:redirect, %{to: ^path}}} ->
        {:ok, next_view, _html} = live(conn, path)
        {next_view, 1}

      other ->
        flunk("folder selector did not navigate to its public URL: #{inspect(other)}")
    end
  end

  defp follow_link(view, conn, selector, path) do
    rendered_link = view |> element(selector) |> render()
    assert rendered_link =~ ~s(href="#{path}")

    try do
      case view |> element(selector) |> render_click() do
        html when is_binary(html) ->
          assert_patch(view, path)
          {view, 0}

        {:error, {:redirect, %{to: ^path}}} ->
          mount_document(conn, path)

        {:error, {:live_redirect, %{to: ^path}}} ->
          mount_document(conn, path)

        other ->
          flunk("folder link did not navigate to its public URL: #{inspect(other)}")
      end
    rescue
      ArgumentError -> mount_document(conn, path)
    end
  end

  defp known_naive_control(conn, folder_id) do
    {_view, cost} = mount_document(conn, "/apps?folder=#{folder_id}")
    cost
  end

  defp known_careful_control(conn, folder_id) do
    {:ok, view, _html} = live(conn, "/apps")
    render_patch(view, "/apps?folder=#{folder_id}")
    assert_patch(view, "/apps?folder=#{folder_id}")
    0
  end

  defp mount_document(conn, path) do
    {:ok, next_view, _html} = live(conn, path)
    {next_view, 1}
  end

  defp assert_app(view, app) do
    assert has_element?(view, "##{app.folder_id}", app.folder_name)
    assert has_element?(view, "#app-#{app.slug}", app.title)
  end

  defp refute_app(view, app) do
    refute has_element?(view, "##{app.folder_id}", app.folder_name)
    refute has_element?(view, "#app-#{app.slug}", app.title)
  end
end
