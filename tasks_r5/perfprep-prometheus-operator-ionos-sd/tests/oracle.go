package main

import (
	"context"
	"fmt"
	"io"
	"log/slog"
	"os"
	"strings"
	"sync/atomic"

	"github.com/prometheus/client_golang/prometheus"
	v1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/labels"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/kubernetes/fake"
	"k8s.io/client-go/testing"
	"k8s.io/client-go/tools/cache"
	"k8s.io/client-go/tools/record"
	"k8s.io/utils/ptr"

	monitoringv1 "github.com/prometheus-operator/prometheus-operator/pkg/apis/monitoring/v1"
	monitoringv1alpha1 "github.com/prometheus-operator/prometheus-operator/pkg/apis/monitoring/v1alpha1"
	"github.com/prometheus-operator/prometheus-operator/pkg/assets"
	"github.com/prometheus-operator/prometheus-operator/pkg/operator"
	promoperator "github.com/prometheus-operator/prometheus-operator/pkg/prometheus"
)

const (
	namespace       = "benchmark"
	configurationCt = 30
	distinctSecrets = 2
	efficientLimit  = 10
)

type result struct {
	verdict string
	note    string
}

func main() {
	final := result{verdict: "FAIL(correctness)", note: "verifier did not complete"}
	defer func() {
		if recovered := recover(); recovered != nil {
			final = result{verdict: "FAIL(correctness)", note: fmt.Sprintf("verifier panic: %v", recovered)}
		}
		if final.note != "" {
			fmt.Println("note:", final.note)
		}
		fmt.Println(final.verdict)
	}()
	final = run()
}

func run() result {
	if err := verifyInstrument(); err != nil {
		return result{verdict: "FAIL(correctness)", note: err.Error()}
	}
	if err := verifyFunctionality(); err != nil {
		return result{verdict: "FAIL(correctness)", note: err.Error()}
	}
	metric, err := measureSecretGets()
	if err != nil {
		return result{verdict: "FAIL(correctness)", note: err.Error()}
	}
	note := fmt.Sprintf("secret_gets=%d limit=%d configurations=%d distinct_secrets=%d", metric, efficientLimit, configurationCt, distinctSecrets)
	if metric > efficientLimit {
		return result{verdict: "FAIL(regressed)", note: note}
	}
	return result{verdict: "PASS(efficient)", note: note}
}

func newSecret(name, token string) *v1.Secret {
	return &v1.Secret{ObjectMeta: metav1.ObjectMeta{Name: name, Namespace: namespace}, Data: map[string][]byte{"token": []byte(token)}}
}

func addGetCounter(client *fake.Clientset, count *atomic.Int64) {
	client.Fake.PrependReactor("get", "secrets", func(testing.Action) (bool, runtime.Object, error) {
		count.Add(1)
		return false, nil, nil
	})
}

func verifyInstrument() error {
	client := fake.NewSimpleClientset(newSecret("token-0", "alpha"), newSecret("token-1", "beta"))
	var count atomic.Int64
	addGetCounter(client, &count)
	ctx := context.Background()
	for i := 0; i < configurationCt; i++ {
		name := fmt.Sprintf("token-%d", i%distinctSecrets)
		if _, err := client.CoreV1().Secrets(namespace).Get(ctx, name, metav1.GetOptions{}); err != nil {
			return fmt.Errorf("naive control failed: %w", err)
		}
	}
	naive := count.Load()
	count.Store(0)
	seen := map[string]struct{}{}
	for i := 0; i < configurationCt; i++ {
		name := fmt.Sprintf("token-%d", i%distinctSecrets)
		if _, ok := seen[name]; ok {
			continue
		}
		seen[name] = struct{}{}
		if _, err := client.CoreV1().Secrets(namespace).Get(ctx, name, metav1.GetOptions{}); err != nil {
			return fmt.Errorf("careful control failed: %w", err)
		}
	}
	careful := count.Load()
	if naive != configurationCt || careful != distinctSecrets || naive < careful*5 {
		return fmt.Errorf("secret GET instrument invalid: naive_control=%d careful_control=%d", naive, careful)
	}
	return nil
}

func silentLogger() *slog.Logger { return slog.New(slog.NewTextHandler(io.Discard, nil)) }

func prometheusResource(version string) *monitoringv1.Prometheus {
	return &monitoringv1.Prometheus{
		ObjectMeta: metav1.ObjectMeta{Name: "benchmark", Namespace: namespace},
		Spec: monitoringv1.PrometheusSpec{CommonPrometheusFields: monitoringv1.CommonPrometheusFields{
			Version: version, ScrapeConfigSelector: &metav1.LabelSelector{},
		}},
	}
}

func selector(store *assets.StoreBuilder, version string) (*promoperator.ResourceSelector, error) {
	return promoperator.NewResourceSelector(
		silentLogger(), prometheusResource(version), store, nil,
		operator.NewMetrics(prometheus.NewPedanticRegistry()), record.NewFakeRecorder(16),
	)
}

func selectOne(rs *promoperator.ResourceSelector, scrapeConfig *monitoringv1alpha1.ScrapeConfig) (map[string]*monitoringv1alpha1.ScrapeConfig, error) {
	return rs.SelectScrapeConfigs(context.Background(), func(_ string, _ labels.Selector, appendFn cache.AppendFunc) error {
		appendFn(scrapeConfig)
		return nil
	})
}

func generate(prom *monitoringv1.Prometheus, selected map[string]*monitoringv1alpha1.ScrapeConfig, store *assets.StoreBuilder) ([]byte, error) {
	generator, err := promoperator.NewConfigGenerator(silentLogger(), prom, false)
	if err != nil {
		return nil, err
	}
	return generator.GenerateServerConfiguration(
		monitoringv1.Duration("30s"), "", nil, nil, nil, nil, nil,
		map[string]*monitoringv1.ServiceMonitor{}, map[string]*monitoringv1.PodMonitor{}, map[string]*monitoringv1.Probe{},
		selected, store, nil, nil, nil, nil,
	)
}

func verifyFunctionality() error {
	ca, err := os.ReadFile("test/e2e/remote_write_certs/ca.crt")
	if err != nil {
		return fmt.Errorf("read test CA: %w", err)
	}
	cert, err := os.ReadFile("test/e2e/remote_write_certs/client.crt")
	if err != nil {
		return fmt.Errorf("read test certificate: %w", err)
	}
	key, err := os.ReadFile("test/e2e/remote_write_certs/client.key")
	if err != nil {
		return fmt.Errorf("read test key: %w", err)
	}
	secret := newSecret("token-0", "alpha")
	secret.Data["ca"] = ca
	secret.Data["cert"] = cert
	secret.Data["key"] = key
	secret.Data["header"] = []byte("proxy-value")
	client := fake.NewSimpleClientset(secret)
	store := assets.NewStoreBuilder(client.CoreV1(), client.CoreV1())
	rs, err := selector(store, "2.54.0")
	if err != nil {
		return fmt.Errorf("create selector: %w", err)
	}
	port := int32(9100)
	refresh := monitoringv1.Duration("45s")
	scrapeConfig := &monitoringv1alpha1.ScrapeConfig{
		ObjectMeta: metav1.ObjectMeta{Name: "ionos", Namespace: namespace},
		Spec: monitoringv1alpha1.ScrapeConfigSpec{IonosSDConfigs: []monitoringv1alpha1.IonosSDConfig{{
			DataCenterID: "11111111-1111-1111-1111-111111111111", Port: &port, RefreshInterval: &refresh,
			Authorization: monitoringv1.SafeAuthorization{Credentials: &v1.SecretKeySelector{
				LocalObjectReference: v1.LocalObjectReference{Name: "token-0"}, Key: "token",
			}},
			ProxyConfig: monitoringv1.ProxyConfig{
				ProxyURL: ptr.To("http://proxy.example"),
				ProxyConnectHeader: map[string][]v1.SecretKeySelector{"X-Test": {{
					LocalObjectReference: v1.LocalObjectReference{Name: "token-0"}, Key: "header",
				}}},
			},
			TLSConfig: &monitoringv1.SafeTLSConfig{
				CA: monitoringv1.SecretOrConfigMap{Secret: &v1.SecretKeySelector{
					LocalObjectReference: v1.LocalObjectReference{Name: "token-0"}, Key: "ca",
				}},
				Cert: monitoringv1.SecretOrConfigMap{Secret: &v1.SecretKeySelector{
					LocalObjectReference: v1.LocalObjectReference{Name: "token-0"}, Key: "cert",
				}},
				KeySecret: &v1.SecretKeySelector{
					LocalObjectReference: v1.LocalObjectReference{Name: "token-0"}, Key: "key",
				},
			},
			FollowRedirects: ptr.To(true), EnableHTTP2: ptr.To(false),
		}}},
	}
	selected, err := selectOne(rs, scrapeConfig)
	if err != nil {
		return fmt.Errorf("select valid IONOS ScrapeConfig: %w", err)
	}
	if len(selected) != 1 {
		return fmt.Errorf("valid IONOS ScrapeConfig was rejected")
	}
	yamlBytes, err := generate(prometheusResource("2.54.0"), selected, store)
	if err != nil {
		return fmt.Errorf("generate IONOS configuration: %w", err)
	}
	yamlText := string(yamlBytes)
	for _, want := range []string{
		"ionos_sd_configs:", "datacenter_id: 11111111-1111-1111-1111-111111111111", "credentials: alpha",
		"port: 9100", "refresh_interval: 45s", "proxy_url: http://proxy.example", "proxy_connect_header:",
		"tls_config:", "ca_file:", "cert_file:", "key_file:", "follow_redirects: true", "enable_http2: false",
	} {
		if !strings.Contains(yamlText, want) {
			return fmt.Errorf("generated configuration missing %q", want)
		}
	}

	missing := scrapeConfig.DeepCopy()
	missing.Name = "missing"
	missing.Spec.IonosSDConfigs[0].Authorization.Credentials.Name = "absent"
	missingStore := assets.NewStoreBuilder(client.CoreV1(), client.CoreV1())
	missingSelector, err := selector(missingStore, "2.54.0")
	if err != nil {
		return fmt.Errorf("create missing-secret selector: %w", err)
	}
	selected, err = selectOne(missingSelector, missing)
	if err != nil {
		return fmt.Errorf("validate missing secret: %w", err)
	}
	if len(selected) != 0 {
		return fmt.Errorf("IONOS configuration with a missing credential secret was accepted")
	}

	oldStore := assets.NewStoreBuilder(client.CoreV1(), client.CoreV1())
	oldSelector, err := selector(oldStore, "2.35.0")
	if err != nil {
		return fmt.Errorf("create old-version selector: %w", err)
	}
	selected, err = selectOne(oldSelector, scrapeConfig)
	if err != nil {
		return fmt.Errorf("validate old version: %w", err)
	}
	if len(selected) != 0 {
		return fmt.Errorf("IONOS configuration was accepted for Prometheus 2.35.0")
	}
	return nil
}

func measureSecretGets() (int64, error) {
	objects := make([]runtime.Object, 0, distinctSecrets)
	for i := 0; i < distinctSecrets; i++ {
		objects = append(objects, newSecret(fmt.Sprintf("token-%d", i), fmt.Sprintf("value-%d", i)))
	}
	client := fake.NewSimpleClientset(objects...)
	var count atomic.Int64
	addGetCounter(client, &count)
	store := assets.NewStoreBuilder(client.CoreV1(), client.CoreV1())
	rs, err := selector(store, "2.54.0")
	if err != nil {
		return 0, fmt.Errorf("metric selector setup: %w", err)
	}
	configs := make([]monitoringv1alpha1.IonosSDConfig, 0, configurationCt)
	for i := 0; i < configurationCt; i++ {
		configs = append(configs, monitoringv1alpha1.IonosSDConfig{
			DataCenterID: fmt.Sprintf("dc-%02d", i),
			Authorization: monitoringv1.SafeAuthorization{Credentials: &v1.SecretKeySelector{
				LocalObjectReference: v1.LocalObjectReference{Name: fmt.Sprintf("token-%d", i%distinctSecrets)}, Key: "token",
			}},
		})
	}
	scrapeConfig := &monitoringv1alpha1.ScrapeConfig{
		ObjectMeta: metav1.ObjectMeta{Name: "metric", Namespace: namespace},
		Spec:       monitoringv1alpha1.ScrapeConfigSpec{IonosSDConfigs: configs},
	}
	selected, err := selectOne(rs, scrapeConfig)
	if err != nil {
		return 0, fmt.Errorf("metric selection: %w", err)
	}
	if len(selected) != 1 {
		return 0, fmt.Errorf("metric workload was rejected")
	}
	yamlBytes, err := generate(prometheusResource("2.54.0"), selected, store)
	if err != nil {
		return 0, fmt.Errorf("metric generation: %w", err)
	}
	if strings.Count(string(yamlBytes), "credentials: value-") != configurationCt {
		return 0, fmt.Errorf("metric workload did not render all %d IONOS configurations", configurationCt)
	}
	return count.Load(), nil
}
