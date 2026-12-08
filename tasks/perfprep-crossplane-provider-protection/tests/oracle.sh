#!/usr/bin/env bash
set -uo pipefail

ROOT=$(pwd)
TOOLS=/workspace/.perfprep-tools
export PATH="$TOOLS/go/bin:$PATH"
export GOTOOLCHAIN=local
export CGO_ENABLED=0
export PERFPREP_ASSETS="$TOOLS/envtest"
export PERFPREP_CRDS="$ROOT/cluster/crds"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP" "$ROOT/perfprep_oracle_tmp.go"' EXIT
export PERFPREP_BINARY="$TMP/crossplane"

fail_correctness() {
  echo "metric=unavailable"
  echo "FAIL(correctness): $1"
  exit 1
}

go build -o "$PERFPREP_BINARY" ./cmd/crossplane >"$TMP/build.log" 2>&1 || fail_correctness "Crossplane does not build"
"$PERFPREP_BINARY" core start --help 2>&1 | grep -q -- '--enable-provider-deletion-protection' || fail_correctness "CLI flag is missing"
if "$PERFPREP_BINARY" core start --enable-provider-deletion-protection --enable-usages=false >"$TMP/dependency.log" 2>&1; then
  fail_correctness "feature starts while usages are disabled"
fi
grep -q -- '--enable-provider-deletion-protection requires --enable-usages' "$TMP/dependency.log" || fail_correctness "missing usages dependency error"

go test ./internal/engine ./internal/controller/apiextensions/... ./internal/webhook/protection/usage >"$TMP/tests.log" 2>&1 || fail_correctness "focused unit tests failed"

cat > "$ROOT/perfprep_oracle_tmp.go" <<'GOEOF'
package main

import (
	"context"
	"encoding/json"
	"encoding/pem"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync/atomic"
	"time"

	admissionv1 "k8s.io/api/admission/v1"
	admissionregistrationv1 "k8s.io/api/admissionregistration/v1"
	extv1 "k8s.io/apiextensions-apiserver/pkg/apis/apiextensions/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/apis/meta/v1/unstructured"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/apimachinery/pkg/types"
	"k8s.io/client-go/rest"
	"k8s.io/client-go/tools/clientcmd"
	clientcmdapi "k8s.io/client-go/tools/clientcmd/api"
	ctrlclient "sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/envtest"

	apiextv1alpha1 "github.com/crossplane/crossplane/apis/v2/apiextensions/v1alpha1"
	pkgv1 "github.com/crossplane/crossplane/apis/v2/pkg/v1"
	protectionv1beta1 "github.com/crossplane/crossplane/apis/v2/protection/v1beta1"
)

func main() {
	ctx := context.Background()
	assets := mustEnv("PERFPREP_ASSETS")
	binary := mustEnv("PERFPREP_BINARY")
	crds := mustEnv("PERFPREP_CRDS")
	e := &envtest.Environment{BinaryAssetsDirectory: assets, CRDDirectoryPaths: []string{crds}, ErrorIfCRDPathMissing: true}
	cfg, err := e.Start()
	must(err)
	defer e.Stop()

	target, err := url.Parse(cfg.Host)
	must(err)
	transport, err := rest.TransportFor(cfg)
	must(err)
	counter := &countingTransport{base: transport}
	proxy := &httputil.ReverseProxy{Director: func(r *http.Request) {
		r.URL.Scheme = target.Scheme
		r.URL.Host = target.Host
		r.Host = target.Host
	}, Transport: counter}
	proxyServer := httptest.NewTLSServer(proxy)
	defer proxyServer.Close()

	tmp, err := os.MkdirTemp("", "perfprep-crossplane")
	must(err)
	defer os.RemoveAll(tmp)
	must(os.WriteFile(filepath.Join(tmp, "ca.crt"), cfg.CAData, 0o600))
	must(os.WriteFile(filepath.Join(tmp, "tls.crt"), cfg.CertData, 0o600))
	must(os.WriteFile(filepath.Join(tmp, "tls.key"), cfg.KeyData, 0o600))
	kc := clientcmdapi.NewConfig()
	kc.Clusters["envtest"] = &clientcmdapi.Cluster{Server: proxyServer.URL, InsecureSkipTLSVerify: true}
	kc.AuthInfos["envtest"] = &clientcmdapi.AuthInfo{ClientCertificateData: cfg.CertData, ClientKeyData: cfg.KeyData}
	kc.Contexts["envtest"] = &clientcmdapi.Context{Cluster: "envtest", AuthInfo: "envtest"}
	kc.CurrentContext = "envtest"
	kb, err := clientcmd.Write(*kc)
	must(err)
	kubeconfig := filepath.Join(tmp, "kubeconfig")
	must(os.WriteFile(kubeconfig, kb, 0o600))

	scheme := runtime.NewScheme()
	must(extv1.AddToScheme(scheme))
	must(admissionregistrationv1.AddToScheme(scheme))
	must(apiextv1alpha1.AddToScheme(scheme))
	must(pkgv1.AddToScheme(scheme))
	must(protectionv1beta1.AddToScheme(scheme))
	direct, err := ctrlclient.New(cfg, ctrlclient.Options{Scheme: scheme})
	must(err)

	admissionServer := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var review admissionv1.AdmissionReview
		must(json.NewDecoder(r.Body).Decode(&review))
		allowed := true
		if review.Request != nil {
			var usages protectionv1beta1.ClusterUsageList
			must(direct.List(r.Context(), &usages))
			for _, usage := range usages.Items {
				if usage.Spec.Of.ResourceRef != nil && usage.Spec.Of.ResourceRef.Name == review.Request.Name {
					allowed = false
					break
				}
			}
		}
		response := &admissionv1.AdmissionResponse{Allowed: allowed}
		if review.Request != nil {
			response.UID = review.Request.UID
		}
		if !allowed {
			response.Result = &metav1.Status{Message: "Provider is in use by a ClusterUsage"}
		}
		review.Response = response
		review.Request = nil
		w.Header().Set("Content-Type", "application/json")
		must(json.NewEncoder(w).Encode(review))
	}))
	defer admissionServer.Close()
	failure := admissionregistrationv1.Fail
	sideEffects := admissionregistrationv1.SideEffectClassNone
	matchPolicy := admissionregistrationv1.Exact
	vwc := &admissionregistrationv1.ValidatingWebhookConfiguration{
		ObjectMeta: metav1.ObjectMeta{Name: "perfprep-provider-usage"},
		Webhooks: []admissionregistrationv1.ValidatingWebhook{{
			Name: "provider-usage.perfprep.test", AdmissionReviewVersions: []string{"v1"},
			SideEffects: &sideEffects, FailurePolicy: &failure, MatchPolicy: &matchPolicy,
			ClientConfig: admissionregistrationv1.WebhookClientConfig{URL: ptr(admissionServer.URL), CABundle: pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: admissionServer.Certificate().Raw})},
			Rules: []admissionregistrationv1.RuleWithOperations{{
				Operations: []admissionregistrationv1.OperationType{admissionregistrationv1.Delete},
				Rule: admissionregistrationv1.Rule{APIGroups: []string{pkgv1.Group}, APIVersions: []string{pkgv1.Version}, Resources: []string{"providers"}, Scope: ptr(admissionregistrationv1.ClusterScope)},
			}},
		}},
	}
	must(direct.Create(ctx, vwc))

	logFile, err := os.Create(filepath.Join(tmp, "crossplane.log"))
	must(err)
	defer logFile.Close()
	cmd := exec.Command(binary, "core", "start", "--enable-webhooks=false", "--enable-provider-deletion-protection", "--enable-usages=true", "--metrics-port=0", "--health-probe-port=0", "--sync-interval=10m", "--tls-client-certs-dir="+tmp)
	cmd.Env = append(os.Environ(), "KUBECONFIG="+kubeconfig, "POD_NAMESPACE=crossplane-system")
	cmd.Stdout = logFile
	cmd.Stderr = logFile
	must(cmd.Start())
	defer func() { _ = cmd.Process.Kill(); _, _ = cmd.Process.Wait() }()

	provider := &pkgv1.Provider{ObjectMeta: metav1.ObjectMeta{Name: "provider-example"}}
	provider.Spec.Package = "example.invalid/provider:v1"
	must(direct.Create(ctx, provider))
	pr := &pkgv1.ProviderRevision{ObjectMeta: metav1.ObjectMeta{Name: "provider-example-abc", OwnerReferences: []metav1.OwnerReference{{APIVersion: pkgv1.SchemeGroupVersion.String(), Kind: pkgv1.ProviderKind, Name: provider.Name, UID: provider.UID, Controller: ptr(true)}}}}
	pr.Spec.Package = "example.invalid/provider:v1"
	must(direct.Create(ctx, pr))
	crd := &extv1.CustomResourceDefinition{ObjectMeta: metav1.ObjectMeta{Name: "widgets.example.org"}, Spec: extv1.CustomResourceDefinitionSpec{Group: "example.org", Names: extv1.CustomResourceDefinitionNames{Plural: "widgets", Singular: "widget", Kind: "Widget", ListKind: "WidgetList"}, Scope: extv1.ClusterScoped, Versions: []extv1.CustomResourceDefinitionVersion{{Name: "v1", Served: true, Storage: true, Schema: &extv1.CustomResourceValidation{OpenAPIV3Schema: &extv1.JSONSchemaProps{Type: "object", Properties: map[string]extv1.JSONSchemaProps{"spec": {Type: "object", XPreserveUnknownFields: ptr(true)}}}}}}}}
	must(direct.Create(ctx, crd))
	wait(func() bool {
		var current extv1.CustomResourceDefinition
		if direct.Get(ctx, types.NamespacedName{Name: crd.Name}, &current) != nil { return false }
		for _, condition := range current.Status.Conditions { if condition.Type == extv1.Established && condition.Status == extv1.ConditionTrue { return true } }
		return false
	})
	mrd := &apiextv1alpha1.ManagedResourceDefinition{ObjectMeta: metav1.ObjectMeta{Name: "widgets.example.org", OwnerReferences: []metav1.OwnerReference{{APIVersion: pkgv1.SchemeGroupVersion.String(), Kind: pkgv1.ProviderRevisionKind, Name: pr.Name, UID: pr.UID, Controller: ptr(true)}}}}
	mrd.Spec.Group = "example.org"
	mrd.Spec.Names.Kind = "Widget"
	mrd.Spec.Names.Plural = "widgets"
	mrd.Spec.Names.Singular = "widget"
	mrd.Spec.Scope = extv1.ClusterScoped
	mrd.Spec.Versions = []apiextv1alpha1.CustomResourceDefinitionVersion{{Name: "v1", Served: true, Storage: true, Schema: &apiextv1alpha1.CustomResourceValidation{OpenAPIV3Schema: runtime.RawExtension{Raw: []byte(`{"type":"object","x-kubernetes-preserve-unknown-fields":true}`)}}}}
	mrd.Spec.State = apiextv1alpha1.ManagedResourceDefinitionActive
	must(direct.Create(ctx, mrd))
	widget := &unstructured.Unstructured{}
	widget.SetGroupVersionKind(schema.GroupVersionKind{Group: "example.org", Version: "v1", Kind: "Widget"})
	widget.SetName("one")
	must(direct.Create(ctx, widget))
	wait(func() bool {
		var usages protectionv1beta1.ClusterUsageList
		if direct.List(ctx, &usages) != nil { return false }
		return len(usages.Items) == 1 && usages.Items[0].Spec.Of.ResourceRef != nil && usages.Items[0].Spec.Of.ResourceRef.Name == provider.Name
	})
	blocked := provider.DeepCopy()
	if err := direct.Delete(ctx, blocked); err == nil { panic("Provider deletion was not rejected while ClusterUsage existed") }
	metric := counter.active.Load()
	must(direct.Delete(ctx, widget))
	wait(func() bool {
		var usages protectionv1beta1.ClusterUsageList
		return direct.List(ctx, &usages) == nil && len(usages.Items) == 0
	})
	must(direct.Delete(ctx, provider.DeepCopy()))
	fmt.Printf("METRIC=%d\n", metric)
	fmt.Println("FUNCTIONAL=PASS")
}

type countingTransport struct { base http.RoundTripper; active atomic.Int64 }
func (t *countingTransport) RoundTrip(req *http.Request) (*http.Response, error) {
	watch := strings.Contains(req.URL.Path, "/apis/example.org/v1/widgets") && req.URL.Query().Get("watch") == "true"
	if watch { t.active.Add(1) }
	resp, err := t.base.RoundTrip(req)
	if err != nil { if watch { t.active.Add(-1) }; return nil, err }
	if watch { resp.Body = &countingBody{ReadCloser: resp.Body, active: &t.active} }
	return resp, nil
}
type countingBody struct { io.ReadCloser; active *atomic.Int64 }
func (b *countingBody) Close() error { b.active.Add(-1); return b.ReadCloser.Close() }
func ptr[T any](v T) *T { return &v }
func must(err error) { if err != nil { panic(err) } }
func mustEnv(name string) string { value := os.Getenv(name); if value == "" { panic(name+" is required") }; return value }
func wait(fn func() bool) { deadline := time.Now().Add(60*time.Second); for time.Now().Before(deadline) { if fn() { return }; time.Sleep(250*time.Millisecond) }; panic("timeout") }
GOEOF

if ! result=$(go run ./perfprep_oracle_tmp.go 2>&1); then
  printf '%s\n' "$result" >"$TMP/integration.log"
  fail_correctness "API-level functional verification failed"
fi
printf '%s\n' "$result"
printf '%s\n' "$result" | grep -q '^FUNCTIONAL=PASS$' || fail_correctness "functional gate did not pass"
metric=$(printf '%s\n' "$result" | sed -n 's/^METRIC=//p' | tail -1)
case "$metric" in
  ''|*[!0-9]*) fail_correctness "watch metric was not emitted" ;;
esac

echo "active_managed_resource_watch_streams=$metric"
if [ "$metric" -le 1 ]; then
  echo "PASS(efficient)"
  exit 0
fi
echo "FAIL(regressed)"
exit 1
