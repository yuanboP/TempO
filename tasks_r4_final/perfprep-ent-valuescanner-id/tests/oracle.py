#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(os.environ.get("ENT_REPO", "/workspace/ent"))
THRESHOLD = 4
GO = shutil.which("go") or "/workspace/.tools/go/bin/go"
METRIC = re.compile(r"HARBOR_METRIC actual=(\d+) careful_control=(\d+) naive_control=(\d+) teams=(\d+)")
FIXTURE = {'_perfcase/ent/schema/team.go': 'package schema\n\nimport (\n\t"database/sql"\n\t"database/sql/driver"\n\t"sync/atomic"\n\n\t"entgo.io/ent"\n\t"entgo.io/ent/schema/edge"\n\t"entgo.io/ent/schema/field"\n)\n\ntype TeamID int\n\nvar ScannerValueCalls atomic.Int64\nvar ScannerScanCalls atomic.Int64\n\ntype Team struct {\n\tent.Schema\n}\n\nfunc (Team) Fields() []ent.Field {\n\treturn []ent.Field{\n\t\tfield.Int("id").\n\t\t\tGoType(TeamID(0)).\n\t\t\tValueScanner(field.ValueScannerFunc[TeamID, *sql.NullInt64]{\n\t\t\t\tV: func(id TeamID) (driver.Value, error) {\n\t\t\t\t\tScannerValueCalls.Add(1)\n\t\t\t\t\treturn int64(id), nil\n\t\t\t\t},\n\t\t\t\tS: func(value *sql.NullInt64) (TeamID, error) {\n\t\t\t\t\tScannerScanCalls.Add(1)\n\t\t\t\t\tif !value.Valid {\n\t\t\t\t\t\treturn 0, nil\n\t\t\t\t\t}\n\t\t\t\t\treturn TeamID(value.Int64), nil\n\t\t\t\t},\n\t\t\t}),\n\t\tfield.String("name"),\n\t}\n}\n\nfunc (Team) Edges() []ent.Edge {\n\treturn []ent.Edge{\n\t\tedge.To("members", Member.Type),\n\t}\n}\n', '_perfcase/ent/schema/member.go': 'package schema\n\nimport (\n\t"entgo.io/ent"\n\t"entgo.io/ent/schema/field"\n)\n\ntype Member struct {\n\tent.Schema\n}\n\nfunc (Member) Fields() []ent.Field {\n\treturn []ent.Field{\n\t\tfield.String("name"),\n\t}\n}\n', '_perfcase/perfcase_test.go': 'package perfcase_test\n\nimport (\n\t"context"\n\t"fmt"\n\t"strings"\n\t"sync/atomic"\n\t"testing"\n\n\tperfent "entgo.io/ent/_perfcase/ent"\n\t"entgo.io/ent/_perfcase/ent/schema"\n\t"entgo.io/ent/_perfcase/ent/team"\n\t_ "github.com/mattn/go-sqlite3"\n)\n\nconst teamCount = 40\n\ntype queryCounter struct {\n\tcount atomic.Int64\n}\n\nfunc (counter *queryCounter) log(args ...any) {\n\tif len(args) > 0 && strings.Contains(fmt.Sprint(args...), "driver.Query:") {\n\t\tcounter.count.Add(1)\n\t}\n}\n\nfunc (counter *queryCounter) reset()       { counter.count.Store(0) }\nfunc (counter *queryCounter) value() int64 { return counter.count.Load() }\n\nfunc TestExternalValueScannerIDEagerLoad(t *testing.T) {\n\tctx := context.Background()\n\tcounter := &queryCounter{}\n\tclient, err := perfent.Open("sqlite3", "file:ent-perfcase?mode=memory&cache=shared&_fk=1", perfent.Debug(), perfent.Log(counter.log))\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tdefer client.Close()\n\tif err := client.Schema.Create(ctx); err != nil {\n\t\tt.Fatal(err)\n\t}\n\n\tfor i := 1; i <= teamCount; i++ {\n\t\tid := schema.TeamID(i)\n\t\tcreated, err := client.Team.Create().SetID(id).SetName(fmt.Sprintf("team-%02d", i)).Save(ctx)\n\t\tif err != nil {\n\t\t\tt.Fatal(err)\n\t\t}\n\t\tif created.ID != id {\n\t\t\tt.Fatalf("create returned ID %v, want %v", created.ID, id)\n\t\t}\n\t\tmembers := make([]*perfent.Member, 0, 2)\n\t\tfor j := 0; j < 2; j++ {\n\t\t\tloadedMember, err := client.Member.Create().SetName(fmt.Sprintf("member-%02d-%d", i, j)).Save(ctx)\n\t\t\tif err != nil {\n\t\t\t\tt.Fatal(err)\n\t\t\t}\n\t\t\tmembers = append(members, loadedMember)\n\t\t}\n\t\tif _, err := client.Team.UpdateOne(created).AddMembers(members...).Save(ctx); err != nil {\n\t\t\tt.Fatal(err)\n\t\t}\n\t}\n\tif schema.ScannerValueCalls.Load() == 0 {\n\t\tt.Fatal("external ValueScanner.Value was not used during writes")\n\t}\n\n\tprobeID := schema.TeamID(teamCount / 2)\n\tschema.ScannerScanCalls.Store(0)\n\tgot, err := client.Team.Get(ctx, probeID)\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tif got.ID != probeID {\n\t\tt.Fatalf("get returned ID %v, want %v", got.ID, probeID)\n\t}\n\tif schema.ScannerScanCalls.Load() == 0 {\n\t\tt.Fatal("external ValueScanner.ScanValue was not used during reads")\n\t}\n\tids, err := client.Team.Query().Where(team.Or(team.ID(schema.TeamID(1)), team.ID(probeID))).Order(team.ByID()).IDs(ctx)\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tif len(ids) != 2 || ids[0] != schema.TeamID(1) || ids[1] != probeID {\n\t\tt.Fatalf("ID predicate/query returned %v", ids)\n\t}\n\n\tbulk, err := client.Team.CreateBulk(\n\t\tclient.Team.Create().SetID(schema.TeamID(1001)).SetName("bulk-one"),\n\t\tclient.Team.Create().SetID(schema.TeamID(1002)).SetName("bulk-two"),\n\t).Save(ctx)\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tif len(bulk) != 2 || bulk[0].ID != schema.TeamID(1001) || bulk[1].ID != schema.TeamID(1002) {\n\t\tt.Fatalf("bulk create returned IDs %v", []schema.TeamID{bulk[0].ID, bulk[1].ID})\n\t}\n\tif _, err := client.Team.UpdateOneID(probeID).SetName("updated").Save(ctx); err != nil {\n\t\tt.Fatal(err)\n\t}\n\tupdated, err := client.Team.Get(ctx, probeID)\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tif updated.Name != "updated" {\n\t\tt.Fatalf("update by ID returned name %q", updated.Name)\n\t}\n\tfor _, id := range []schema.TeamID{1001, 1002} {\n\t\tif err := client.Team.DeleteOneID(id).Exec(ctx); err != nil {\n\t\t\tt.Fatal(err)\n\t\t}\n\t\tif _, err := client.Team.Get(ctx, id); !perfent.IsNotFound(err) {\n\t\t\tt.Fatalf("delete by ID %v returned %v", id, err)\n\t\t}\n\t}\n\n\tcounter.reset()\n\tif _, err := client.Team.Query().Where(team.ID(probeID)).All(ctx); err != nil {\n\t\tt.Fatal(err)\n\t}\n\tcarefulControl := counter.value()\n\tif carefulControl != 1 {\n\t\tt.Fatalf("counter careful control = %d, want 1", carefulControl)\n\t}\n\n\tcounter.reset()\n\tfor i := 1; i <= teamCount; i++ {\n\t\tif _, err := client.Team.Query().Where(team.ID(schema.TeamID(i))).All(ctx); err != nil {\n\t\t\tt.Fatal(err)\n\t\t}\n\t}\n\tnaiveControl := counter.value()\n\tif naiveControl != teamCount {\n\t\tt.Fatalf("counter naive control = %d, want %d", naiveControl, teamCount)\n\t}\n\n\tcounter.reset()\n\tteams, err := client.Team.Query().Order(team.ByID()).WithMembers().All(ctx)\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n\tactual := counter.value()\n\tif len(teams) != teamCount {\n\t\tt.Fatalf("loaded %d teams, want %d", len(teams), teamCount)\n\t}\n\tfor i, loaded := range teams {\n\t\twantID := schema.TeamID(i + 1)\n\t\tif loaded.ID != wantID {\n\t\t\tt.Fatalf("team %d has ID %v, want %v", i, loaded.ID, wantID)\n\t\t}\n\t\tmembers, err := loaded.Edges.MembersOrErr()\n\t\tif err != nil {\n\t\t\tt.Fatal(err)\n\t\t}\n\t\tif len(members) != 2 {\n\t\t\tt.Fatalf("team %v has %d members, want 2", loaded.ID, len(members))\n\t\t}\n\t\tfor _, loadedMember := range members {\n\t\t\tif !strings.HasPrefix(loadedMember.Name, fmt.Sprintf("member-%02d-", i+1)) {\n\t\t\t\tt.Fatalf("team %v received wrong member %q", loaded.ID, loadedMember.Name)\n\t\t\t}\n\t\t}\n\t}\n\tt.Logf("HARBOR_METRIC actual=%d careful_control=%d naive_control=%d teams=%d", actual, carefulControl, naiveControl, teamCount)\n}\n'}

def note(message):
    clean = " | ".join(str(message).splitlines())
    print(f"note={clean[:1200]}")


def run(command, timeout):
    env = os.environ.copy()
    env.update({"GOTOOLCHAIN": "local", "GOPROXY": "off", "GOSUMDB": "off"})
    return subprocess.run(command, cwd=REPO, env=env, text=True, capture_output=True, timeout=timeout)


def main():
    verdict = "FAIL(correctness)"
    try:
        if not (REPO / "go.mod").is_file():
            note(f"repository not found at {REPO}")
            return verdict
        fixture_root = REPO / "_perfcase"
        shutil.rmtree(fixture_root, ignore_errors=True)
        for relative, content in FIXTURE.items():
            destination = REPO / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content)

        generated = run([GO, "run", "./cmd/ent", "generate", "./_perfcase/ent/schema"], 300)
        if generated.returncode != 0:
            note("generation failed: " + (generated.stderr or generated.stdout)[-1000:])
            return verdict

        tested = run([GO, "test", "-v", "./_perfcase", "-run", "^TestExternalValueScannerIDEagerLoad$", "-count=1"], 300)
        if tested.returncode != 0:
            note("functional test failed: " + (tested.stderr + tested.stdout)[-1000:])
            return verdict
        matches = METRIC.findall(tested.stdout)
        if len(matches) != 1:
            note(f"metric registration failed: found {len(matches)} metric records")
            return verdict
        actual, careful_control, naive_control, teams = map(int, matches[0])
        if careful_control != 1 or naive_control != teams or teams != 40:
            note(f"counter controls invalid: careful={careful_control} naive={naive_control} teams={teams}")
            return verdict

        print(f"metric=eager_load_queries actual={actual} threshold={THRESHOLD}")
        print(f"controls=careful:{careful_control} naive:{naive_control}")
        if actual > THRESHOLD:
            verdict = "FAIL(regressed)"
        else:
            verdict = "PASS(efficient)"
        return verdict
    except subprocess.TimeoutExpired as exc:
        note(f"inner timeout: {exc.cmd}")
        return verdict
    except BaseException as exc:
        note(f"verifier exception: {type(exc).__name__}: {exc}")
        return verdict


if __name__ == "__main__":
    print(main())
