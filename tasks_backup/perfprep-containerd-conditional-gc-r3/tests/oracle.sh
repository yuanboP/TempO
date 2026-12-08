#!/usr/bin/env bash
set -uo pipefail

repo="${REPO_DIR:-/workspace/containerd}"
cd "$repo" || {
  echo "ORACLE VERDICT=FAIL(correctness) reason=repository-not-found"
  exit 1
}

test_file="core/metadata/zz_perfprep_oracle_test.go"
if [[ -e "$test_file" ]]; then
  echo "ORACLE VERDICT=FAIL(correctness) reason=oracle-path-collision"
  exit 1
fi
trap 'rm -f "$test_file"' EXIT

cat > "$test_file" <<'GOEOF'
package metadata_test

import (
	"bytes"
	"context"
	"fmt"
	"runtime"
	"strings"
	"sync"
	"syscall"
	"testing"
	"time"

	"github.com/containerd/errdefs"
	"github.com/opencontainers/go-digest"
	ocispec "github.com/opencontainers/image-spec/specs-go/v1"
	bolt "go.etcd.io/bbolt"

	"github.com/containerd/containerd/v2/core/content"
	"github.com/containerd/containerd/v2/core/metadata"
	"github.com/containerd/containerd/v2/core/mount"
	"github.com/containerd/containerd/v2/core/snapshots"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	contentlocal "github.com/containerd/containerd/v2/plugins/content/local"
)

const (
	oracleNamespace       = "perfprep"
	oracleSnapshotterName = "overlay"
	oracleRootLabel       = "containerd.io/gc.root"
	oracleConditionalRef  = "containerd.io/gc.cond.snapshot.overlay"
	oracleConditionalUsed = "containerd.io/gc.cond.value-usedat"
	oracleDirectRef       = "containerd.io/gc.ref.snapshot.overlay"
)

type oracleSnapshotter struct {
	mu    sync.Mutex
	infos map[string]snapshots.Info
}

func newOracleSnapshotter() *oracleSnapshotter {
	return &oracleSnapshotter{infos: map[string]snapshots.Info{}}
}

func (s *oracleSnapshotter) Stat(_ context.Context, key string) (snapshots.Info, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	info, ok := s.infos[key]
	if !ok {
		return snapshots.Info{}, fmt.Errorf("snapshot %s: %w", key, errdefs.ErrNotFound)
	}
	return info, nil
}

func (s *oracleSnapshotter) Update(_ context.Context, info snapshots.Info, _ ...string) (snapshots.Info, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	current, ok := s.infos[info.Name]
	if !ok {
		return snapshots.Info{}, fmt.Errorf("snapshot %s: %w", info.Name, errdefs.ErrNotFound)
	}
	current.Labels = info.Labels
	current.Updated = time.Now().UTC()
	s.infos[info.Name] = current
	return current, nil
}

func (s *oracleSnapshotter) Usage(context.Context, string) (snapshots.Usage, error) {
	return snapshots.Usage{}, nil
}

func (s *oracleSnapshotter) Mounts(context.Context, string) ([]mount.Mount, error) {
	return nil, nil
}

func (s *oracleSnapshotter) Prepare(_ context.Context, key, parent string, opts ...snapshots.Opt) ([]mount.Mount, error) {
	return nil, s.create(key, parent, snapshots.KindActive, opts...)
}

func (s *oracleSnapshotter) View(_ context.Context, key, parent string, opts ...snapshots.Opt) ([]mount.Mount, error) {
	return nil, s.create(key, parent, snapshots.KindView, opts...)
}

func (s *oracleSnapshotter) create(key, parent string, kind snapshots.Kind, opts ...snapshots.Opt) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.infos[key]; ok {
		return fmt.Errorf("snapshot %s: %w", key, errdefs.ErrAlreadyExists)
	}
	info := snapshots.Info{Name: key, Parent: parent, Kind: kind, Created: time.Now().UTC(), Updated: time.Now().UTC()}
	for _, opt := range opts {
		if err := opt(&info); err != nil {
			return err
		}
	}
	s.infos[key] = info
	return nil
}

func (s *oracleSnapshotter) Commit(_ context.Context, name, key string, opts ...snapshots.Opt) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	active, ok := s.infos[key]
	if !ok {
		return fmt.Errorf("snapshot %s: %w", key, errdefs.ErrNotFound)
	}
	if _, ok := s.infos[name]; ok {
		return fmt.Errorf("snapshot %s: %w", name, errdefs.ErrAlreadyExists)
	}
	info := snapshots.Info{Name: name, Parent: active.Parent, Kind: snapshots.KindCommitted, Created: time.Now().UTC(), Updated: time.Now().UTC()}
	for _, opt := range opts {
		if err := opt(&info); err != nil {
			return err
		}
	}
	delete(s.infos, key)
	s.infos[name] = info
	return nil
}

func (s *oracleSnapshotter) Remove(_ context.Context, key string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.infos[key]; !ok {
		return fmt.Errorf("snapshot %s: %w", key, errdefs.ErrNotFound)
	}
	delete(s.infos, key)
	return nil
}

func (s *oracleSnapshotter) Walk(ctx context.Context, fn snapshots.WalkFunc, _ ...string) error {
	s.mu.Lock()
	infos := make([]snapshots.Info, 0, len(s.infos))
	for _, info := range s.infos {
		infos = append(infos, info)
	}
	s.mu.Unlock()
	for _, info := range infos {
		if err := fn(ctx, info); err != nil {
			return err
		}
	}
	return nil
}

func (s *oracleSnapshotter) Close() error { return nil }

type oracleFixture struct {
	ctx         context.Context
	db          *metadata.DB
	content     content.Store
	snapshots   snapshots.Snapshotter
	digests     []digest.Digest
	names       []string
	recentValue string
}

func newOracleFixture(t *testing.T, count int, matching int, conditional bool) *oracleFixture {
	t.Helper()
	ctx := namespaces.WithNamespace(context.Background(), oracleNamespace)
	boltDB, err := bolt.Open(t.TempDir()+"/metadata.db", 0o600, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = boltDB.Close() })
	backendContent, err := contentlocal.NewStore(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	backendSnapshots := newOracleSnapshotter()
	db := metadata.NewDB(boltDB, backendContent, map[string]snapshots.Snapshotter{oracleSnapshotterName: backendSnapshots})
	if err := db.Init(ctx); err != nil {
		t.Fatal(err)
	}
	fixture := &oracleFixture{
		ctx:         ctx,
		db:          db,
		content:     db.ContentStore(),
		snapshots:   db.Snapshotter(oracleSnapshotterName),
		digests:     make([]digest.Digest, 0, count),
		names:       make([]string, 0, count),
		recentValue: time.Now().Add(-30 * time.Minute).UTC().Format(time.RFC3339),
	}
	oldValue := time.Now().Add(-3 * time.Hour).UTC().Format(time.RFC3339)
	for i := 0; i < count; i++ {
		name := strings.Repeat("snapshot-key-padding-", 24) + fmt.Sprintf("%06d", i)
		active := "active-" + name
		if _, err := fixture.snapshots.Prepare(ctx, active, ""); err != nil {
			t.Fatal(err)
		}
		value := oldValue
		if i < matching {
			value = fixture.recentValue
		}
		labels := map[string]string{}
		if conditional {
			labels[oracleConditionalUsed] = value
		}
		if err := fixture.snapshots.Commit(ctx, name, active, snapshots.WithLabels(labels)); err != nil {
			t.Fatal(err)
		}
		data := []byte(fmt.Sprintf("content-%06d", i))
		dgst := digest.FromBytes(data)
		contentLabels := map[string]string{oracleRootLabel: "true"}
		if conditional {
			contentLabels[oracleConditionalRef] = "usedat<2h|" + name
		} else {
			contentLabels[oracleDirectRef] = name
		}
		desc := ocispec.Descriptor{Digest: dgst, Size: int64(len(data))}
		if err := content.WriteBlob(ctx, fixture.content, fmt.Sprintf("oracle-%06d", i), bytes.NewReader(data), desc, content.WithLabels(contentLabels)); err != nil {
			t.Fatal(err)
		}
		fixture.names = append(fixture.names, name)
		fixture.digests = append(fixture.digests, dgst)
	}
	return fixture
}

func (f *oracleFixture) setConditional(t *testing.T, count int) {
	t.Helper()
	for i := range f.names {
		snapshotInfo, err := f.snapshots.Stat(f.ctx, f.names[i])
		if err != nil {
			t.Fatal(err)
		}
		snapshotInfo.Labels = map[string]string{}
		if i < count {
			snapshotInfo.Labels[oracleConditionalUsed] = f.recentValue
		}
		if _, err := f.snapshots.Update(f.ctx, snapshotInfo, "labels"); err != nil {
			t.Fatal(err)
		}

		contentInfo, err := f.content.Info(f.ctx, f.digests[i])
		if err != nil {
			t.Fatal(err)
		}
		contentInfo.Labels = map[string]string{oracleRootLabel: "true"}
		if i < count {
			contentInfo.Labels[oracleConditionalRef] = "usedat<2h|" + f.names[i]
		} else {
			contentInfo.Labels[oracleDirectRef] = f.names[i]
		}
		if _, err := f.content.Update(f.ctx, contentInfo, "labels"); err != nil {
			t.Fatal(err)
		}
	}
}

func oracleProcessCPU(t *testing.T) time.Duration {
	t.Helper()
	var usage syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &usage); err != nil {
		t.Fatal(err)
	}
	return time.Duration(usage.Utime.Sec+usage.Stime.Sec)*time.Second + time.Duration(usage.Utime.Usec+usage.Stime.Usec)*time.Microsecond
}

func oracleCollect(t *testing.T, db *metadata.DB) time.Duration {
	t.Helper()
	runtime.GC()
	start := oracleProcessCPU(t)
	if _, err := db.GarbageCollect(context.Background()); err != nil {
		t.Fatal(err)
	}
	return oracleProcessCPU(t) - start
}

func TestPerfPrepOracle(t *testing.T) {
	functional := newOracleFixture(t, 6, 4, true)
	_ = oracleCollect(t, functional.db)
	correct := true
	for i, name := range functional.names {
		_, err := functional.snapshots.Stat(functional.ctx, name)
		if i < 4 {
			correct = correct && err == nil
		} else {
			correct = correct && errdefs.IsNotFound(err)
		}
	}
	if !correct {
		fmt.Printf("ORACLE VERDICT=FAIL(correctness)\n")
		t.FailNow()
	}

	performance := newOracleFixture(t, 20000, 0, false)
	directDuration := oracleCollect(t, performance.db)
	performance.setConditional(t, 10000)
	smallDuration := oracleCollect(t, performance.db)
	performance.setConditional(t, 20000)
	largeDuration := oracleCollect(t, performance.db)
	scalingRatio := float64(largeDuration) / float64(smallDuration)
	largeOverhead := float64(largeDuration) / float64(directDuration)
	verdict := "PASS(efficient)"
	if scalingRatio >= 3.0 || largeOverhead >= 1.8 {
		verdict = "FAIL(regressed)"
	}
	fmt.Printf("ORACLE functional_remaining=4 direct20000=%s conditional10000=%s conditional20000=%s scaling_ratio=%.3f overhead20000=%.3f VERDICT=%s\n", directDuration, smallDuration, largeDuration, scalingRatio, largeOverhead, verdict)
	if verdict != "PASS(efficient)" {
		t.Fail()
	}
}
GOEOF

output="$(go test ./core/metadata -run '^TestPerfPrepOracle$' -count=1 -v 2>&1)"
status=$?
printf '%s\n' "$output"

if ! grep -q 'VERDICT=' <<<"$output"; then
  echo "ORACLE VERDICT=FAIL(correctness) reason=test-failed-before-functional-verdict"
  status=1
fi

if [[ -d /logs/verifier ]]; then
  if grep -q 'VERDICT=PASS(efficient)' <<<"$output"; then
    printf '1\n' > /logs/verifier/reward.txt
  else
    printf '0\n' > /logs/verifier/reward.txt
  fi
fi

exit "$status"
