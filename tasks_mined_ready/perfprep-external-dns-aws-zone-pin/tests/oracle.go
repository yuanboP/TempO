/*
Copyright 2026 The Kubernetes Authors.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
*/

package main

import (
	"context"
	"encoding/xml"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"sort"
	"strings"
	"sync"
	"time"

	"sigs.k8s.io/external-dns/endpoint"
	"sigs.k8s.io/external-dns/pkg/apis/externaldns"
	"sigs.k8s.io/external-dns/plan"
	route53provider "sigs.k8s.io/external-dns/provider/aws"
)

const (
	annotationKey = "aws/hosted-zone-id"
	pinnedCount   = 20
	metricLimit   = 2
)

type route53Spy struct {
	mu          sync.Mutex
	listCalls   int
	getCalls    int
	submissions map[string][]string
}

type changeRequest struct {
	Changes []struct {
		Record struct {
			Name string `xml:"Name"`
		} `xml:"ResourceRecordSet"`
	} `xml:"ChangeBatch>Changes>Change"`
}

func newRoute53Spy() *route53Spy {
	return &route53Spy{submissions: map[string][]string{}}
}

func (s *route53Spy) reset() {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.listCalls = 0
	s.getCalls = 0
	s.submissions = map[string][]string{}
}

func (s *route53Spy) counts() (int, int) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.listCalls, s.getCalls
}

func (s *route53Spy) snapshot() map[string][]string {
	s.mu.Lock()
	defer s.mu.Unlock()
	result := make(map[string][]string, len(s.submissions))
	for zone, names := range s.submissions {
		result[zone] = append([]string(nil), names...)
		sort.Strings(result[zone])
	}
	return result
}

func (s *route53Spy) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	const prefix = "/2013-04-01/hostedzone"
	w.Header().Set("Content-Type", "application/xml")

	switch {
	case r.Method == http.MethodGet && r.URL.Path == prefix:
		s.mu.Lock()
		s.listCalls++
		s.mu.Unlock()
		_, _ = io.WriteString(w, listHostedZonesXML)
	case r.Method == http.MethodGet && strings.HasPrefix(r.URL.Path, prefix+"/"):
		s.mu.Lock()
		s.getCalls++
		s.mu.Unlock()
		zoneID := strings.TrimPrefix(r.URL.Path, prefix+"/")
		zoneID = strings.TrimSuffix(zoneID, "/")
		zone, ok := zonesByID[zoneID]
		if !ok {
			w.WriteHeader(http.StatusNotFound)
			_, _ = io.WriteString(w, `<ErrorResponse><Error><Code>NoSuchHostedZone</Code><Message>not found</Message></Error></ErrorResponse>`)
			return
		}
		_, _ = fmt.Fprintf(w, getHostedZoneTemplate, zone.id, zone.name, zone.private)
	case r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/rrset"):
		zoneID := strings.TrimSuffix(strings.TrimPrefix(r.URL.Path, prefix+"/"), "/rrset")
		body, err := io.ReadAll(r.Body)
		if err != nil {
			w.WriteHeader(http.StatusBadRequest)
			return
		}
		var request changeRequest
		if err := xml.Unmarshal(body, &request); err != nil {
			w.WriteHeader(http.StatusBadRequest)
			return
		}
		s.mu.Lock()
		for _, change := range request.Changes {
			s.submissions[zoneID] = append(s.submissions[zoneID], strings.TrimSuffix(change.Record.Name, "."))
		}
		s.mu.Unlock()
		_, _ = io.WriteString(w, changeResponseXML)
	default:
		w.WriteHeader(http.StatusNotFound)
		_, _ = io.WriteString(w, `<ErrorResponse><Error><Code>NotFound</Code></Error></ErrorResponse>`)
	}
}

type zone struct {
	id      string
	name    string
	private bool
}

var zonesByID = map[string]zone{
	"ZPUB":   {id: "ZPUB", name: "shared.example.com.", private: false},
	"ZPRV":   {id: "ZPRV", name: "shared.example.com.", private: true},
	"ZOTHER": {id: "ZOTHER", name: "other.example.net.", private: false},
}

const listHostedZonesXML = `<?xml version="1.0" encoding="UTF-8"?>
<ListHostedZonesResponse xmlns="https://route53.amazonaws.com/doc/2013-04-01/">
  <HostedZones>
    <HostedZone><Id>/hostedzone/ZPUB</Id><Name>shared.example.com.</Name><CallerReference>pub</CallerReference><Config><PrivateZone>false</PrivateZone></Config><ResourceRecordSetCount>0</ResourceRecordSetCount></HostedZone>
    <HostedZone><Id>/hostedzone/ZPRV</Id><Name>shared.example.com.</Name><CallerReference>prv</CallerReference><Config><PrivateZone>true</PrivateZone></Config><ResourceRecordSetCount>0</ResourceRecordSetCount></HostedZone>
    <HostedZone><Id>/hostedzone/ZOTHER</Id><Name>other.example.net.</Name><CallerReference>other</CallerReference><Config><PrivateZone>false</PrivateZone></Config><ResourceRecordSetCount>0</ResourceRecordSetCount></HostedZone>
  </HostedZones>
  <IsTruncated>false</IsTruncated><MaxItems>100</MaxItems>
</ListHostedZonesResponse>`

const getHostedZoneTemplate = `<?xml version="1.0" encoding="UTF-8"?>
<GetHostedZoneResponse xmlns="https://route53.amazonaws.com/doc/2013-04-01/">
  <HostedZone><Id>/hostedzone/%s</Id><Name>%s</Name><CallerReference>get</CallerReference><Config><PrivateZone>%t</PrivateZone></Config><ResourceRecordSetCount>0</ResourceRecordSetCount></HostedZone>
  <DelegationSet><NameServers><NameServer>ns.example.</NameServer></NameServers></DelegationSet>
</GetHostedZoneResponse>`

const changeResponseXML = `<?xml version="1.0" encoding="UTF-8"?>
<ChangeResourceRecordSetsResponse xmlns="https://route53.amazonaws.com/doc/2013-04-01/">
  <ChangeInfo><Id>/change/C1</Id><Status>PENDING</Status><SubmittedAt>2026-01-01T00:00:00Z</SubmittedAt></ChangeInfo>
</ChangeResourceRecordSetsResponse>`

func main() {
	result, note := run()
	fmt.Printf("note: %s\n", note)
	fmt.Printf("RESULT=%s\n", result)
}

func run() (result string, note string) {
	defer func() {
		if recovered := recover(); recovered != nil {
			result = "correctness"
			note = fmt.Sprintf("oracle panic: %v", recovered)
		}
	}()

	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()

	spy := newRoute53Spy()
	server := httptest.NewServer(spy)
	defer server.Close()

	if err := verifyInstrument(ctx, server.URL, spy); err != nil {
		return "correctness", "instrument control failed: " + err.Error()
	}

	for key, value := range map[string]string{
		"AWS_ACCESS_KEY_ID":         "benchmark",
		"AWS_SECRET_ACCESS_KEY":     "benchmark",
		"AWS_REGION":                "us-east-1",
		"AWS_EC2_METADATA_DISABLED": "true",
		"AWS_ENDPOINT_URL_ROUTE_53": server.URL,
		"AWS_MAX_ATTEMPTS":          "1",
	} {
		if err := os.Setenv(key, value); err != nil {
			return "correctness", "failed to configure local AWS endpoint: " + err.Error()
		}
	}

	cfg := externaldns.NewConfig()
	cfg.AWSZoneCacheDuration = time.Hour
	cfg.AWSBatchChangeInterval = 0
	cfg.AWSBatchChangeSize = 1000
	cfg.AWSBatchChangeSizeBytes = 32000
	cfg.AWSBatchChangeSizeValues = 1000
	provider, err := route53provider.New(ctx, cfg, endpoint.NewDomainFilter([]string{}))
	if err != nil {
		return "correctness", "provider construction failed: " + err.Error()
	}

	if err := provider.ApplyChanges(ctx, &plan.Changes{}); err != nil {
		return "correctness", "zone warmup failed: " + err.Error()
	}
	spy.reset()

	if err := provider.ApplyChanges(ctx, benchmarkChanges()); err != nil {
		return "correctness", "ApplyChanges failed: " + err.Error()
	}

	if err := verifyPlacement(spy.snapshot()); err != nil {
		return "correctness", err.Error()
	}

	listCalls, getCalls := spy.counts()
	lookupCalls := listCalls + getCalls
	metricNote := fmt.Sprintf("zone_lookup_calls=%d (list=%d get=%d), limit=%d, pinned_endpoints=%d", lookupCalls, listCalls, getCalls, metricLimit, pinnedCount+3)
	if lookupCalls > metricLimit {
		return "regressed", metricNote
	}
	return "efficient", metricNote
}

func verifyInstrument(ctx context.Context, baseURL string, spy *route53Spy) error {
	spy.reset()
	if list, get := spy.counts(); list != 0 || get != 0 {
		return fmt.Errorf("careful control was not zero: list=%d get=%d", list, get)
	}
	for i := 0; i < 7; i++ {
		request, err := http.NewRequestWithContext(ctx, http.MethodGet, baseURL+"/2013-04-01/hostedzone", nil)
		if err != nil {
			return err
		}
		response, err := http.DefaultClient.Do(request)
		if err != nil {
			return err
		}
		_, _ = io.Copy(io.Discard, response.Body)
		_ = response.Body.Close()
	}
	list, get := spy.counts()
	if list != 7 || get != 0 {
		return fmt.Errorf("naive control expected 7 list calls, got list=%d get=%d", list, get)
	}
	spy.reset()
	return nil
}

func benchmarkChanges() *plan.Changes {
	changes := &plan.Changes{}
	for i := 0; i < pinnedCount; i++ {
		zoneID := "ZPUB"
		if i%2 == 1 {
			zoneID = "ZPRV"
		}
		name := fmt.Sprintf("p%02d.shared.example.com", i)
		desired := endpoint.NewEndpoint(name, endpoint.RecordTypeA, "192.0.2.10").WithProviderSpecific(annotationKey, zoneID)
		switch i % 5 {
		case 0:
			changes.Delete = append(changes.Delete, desired)
		case 1:
			current := endpoint.NewEndpoint(name, endpoint.RecordTypeA, "192.0.2.9").WithProviderSpecific(annotationKey, zoneID)
			changes.UpdateOld = append(changes.UpdateOld, current)
			changes.UpdateNew = append(changes.UpdateNew, desired)
		default:
			changes.Create = append(changes.Create, desired)
		}
	}
	changes.Create = append(changes.Create,
		endpoint.NewEndpoint("prefixed.shared.example.com", endpoint.RecordTypeA, "192.0.2.20").WithProviderSpecific(annotationKey, "/hostedzone/ZPRV"),
		endpoint.NewEndpoint("unknown.shared.example.com", endpoint.RecordTypeA, "192.0.2.21").WithProviderSpecific(annotationKey, "ZUNKNOWN"),
		endpoint.NewEndpoint("unsuitable.shared.example.com", endpoint.RecordTypeA, "192.0.2.22").WithProviderSpecific(annotationKey, "ZOTHER"),
		endpoint.NewEndpoint("fanout.shared.example.com", endpoint.RecordTypeA, "192.0.2.23"),
	)
	return changes
}

func verifyPlacement(got map[string][]string) error {
	expected := map[string][]string{
		"ZPUB": {"fanout.shared.example.com", "p00.shared.example.com", "p02.shared.example.com", "p04.shared.example.com", "p06.shared.example.com", "p08.shared.example.com", "p10.shared.example.com", "p12.shared.example.com", "p14.shared.example.com", "p16.shared.example.com", "p18.shared.example.com"},
		"ZPRV": {"fanout.shared.example.com", "p01.shared.example.com", "p03.shared.example.com", "p05.shared.example.com", "p07.shared.example.com", "p09.shared.example.com", "p11.shared.example.com", "p13.shared.example.com", "p15.shared.example.com", "p17.shared.example.com", "p19.shared.example.com", "prefixed.shared.example.com"},
	}
	for zoneID, names := range expected {
		sort.Strings(names)
		if strings.Join(got[zoneID], ",") != strings.Join(names, ",") {
			return fmt.Errorf("incorrect placement for %s: got=%v want=%v", zoneID, got[zoneID], names)
		}
	}
	if len(got["ZOTHER"]) != 0 {
		return fmt.Errorf("unsuitable pinned zone received records: %v", got["ZOTHER"])
	}
	for zoneID := range got {
		if zoneID != "ZPUB" && zoneID != "ZPRV" && len(got[zoneID]) != 0 {
			return fmt.Errorf("unexpected submissions to zone %s: %v", zoneID, got[zoneID])
		}
	}
	return nil
}
