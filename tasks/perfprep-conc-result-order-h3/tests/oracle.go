package main

import (
	"context"
	"errors"
	"fmt"
	"runtime"
	"runtime/debug"

	"github.com/sourcegraph/conc/pool"
)

const (
	functionalTasks = 48
	metricTasks     = 256
	metricThreshold = 8 << 20
)

type payload struct {
	ID  int
	Pad [262136]byte
}

var payloadSink []payload

func main() {
	verdict := "FAIL(correctness)"
	note := ""
	defer func() {
		if recovered := recover(); recovered != nil {
			note = fmt.Sprintf("panic: %v", recovered)
			verdict = "FAIL(correctness)"
		}
		if note != "" {
			fmt.Printf("note=%s\n", note)
		}
		fmt.Println(verdict)
	}()

	if err := functionalChecks(); err != nil {
		note = err.Error()
		return
	}

	oldGC := debug.SetGCPercent(-1)
	defer debug.SetGCPercent(oldGC)
	knownNaive := allocatedBytes(func() {
		payloadSink = make([]payload, metricTasks+1)
	})
	knownStorage := make([]payload, metricTasks+1)
	knownCareful := allocatedBytes(func() {
		payloadSink = knownStorage
	})
	fmt.Printf("control_naive_wait_alloc_bytes=%d\n", knownNaive)
	fmt.Printf("control_careful_wait_alloc_bytes=%d\n", knownCareful)
	if knownNaive < 5*metricThreshold || knownCareful > metricThreshold {
		note = fmt.Sprintf("dead allocation instrument: naive=%d careful=%d threshold=%d", knownNaive, knownCareful, metricThreshold)
		return
	}

	candidate := candidateWaitAllocations()
	fmt.Printf("candidate_wait_alloc_bytes=%d\n", candidate)
	fmt.Printf("threshold_bytes=%d\n", metricThreshold)
	if candidate > metricThreshold {
		verdict = "FAIL(regressed)"
		return
	}
	verdict = "PASS(efficient)"
}

func functionalChecks() error {
	if err := checkResultPool(); err != nil {
		return fmt.Errorf("ResultPool ordering: %w", err)
	}
	if err := checkResultErrorPool(false); err != nil {
		return fmt.Errorf("ResultErrorPool ordering: %w", err)
	}
	if err := checkResultErrorPool(true); err != nil {
		return fmt.Errorf("ResultErrorPool WithCollectErrored ordering: %w", err)
	}
	if err := checkResultContextPool(false); err != nil {
		return fmt.Errorf("ResultContextPool ordering: %w", err)
	}
	if err := checkResultContextPool(true); err != nil {
		return fmt.Errorf("ResultContextPool WithCollectErrored ordering: %w", err)
	}
	return nil
}

func checkResultPool() error {
	p := pool.NewWithResults[int]()
	gates := make([]chan struct{}, functionalTasks)
	for index := range gates {
		gates[index] = make(chan struct{})
		index := index
		p.Go(func() int {
			<-gates[index]
			return index
		})
	}
	for index := len(gates) - 1; index >= 0; index-- {
		close(gates[index])
	}
	return expectSequence(p.Wait(), false)
}

func checkResultErrorPool(collectErrored bool) error {
	p := pool.NewWithResults[int]().WithErrors()
	if collectErrored {
		p.WithCollectErrored()
	}
	gates := make([]chan struct{}, functionalTasks)
	for index := range gates {
		gates[index] = make(chan struct{})
		index := index
		p.Go(func() (int, error) {
			<-gates[index]
			if index%5 == 1 {
				return index, errors.New("expected")
			}
			return index, nil
		})
	}
	for index := len(gates) - 1; index >= 0; index-- {
		close(gates[index])
	}
	results, err := p.Wait()
	if err == nil {
		return errors.New("Wait returned no error")
	}
	return expectSequence(results, !collectErrored)
}

func checkResultContextPool(collectErrored bool) error {
	p := pool.NewWithResults[int]().WithContext(context.Background())
	if collectErrored {
		p.WithCollectErrored()
	}
	gates := make([]chan struct{}, functionalTasks)
	for index := range gates {
		gates[index] = make(chan struct{})
		index := index
		p.Go(func(context.Context) (int, error) {
			<-gates[index]
			if index%5 == 1 {
				return index, errors.New("expected")
			}
			return index, nil
		})
	}
	for index := len(gates) - 1; index >= 0; index-- {
		close(gates[index])
	}
	results, err := p.Wait()
	if err == nil {
		return errors.New("Wait returned no error")
	}
	return expectSequence(results, !collectErrored)
}

func expectSequence(results []int, skipErrored bool) error {
	expected := 0
	for _, result := range results {
		for skipErrored && expected%5 == 1 {
			expected++
		}
		if result != expected {
			return fmt.Errorf("got %d, want submitted value %d", result, expected)
		}
		expected++
	}
	for skipErrored && expected < functionalTasks && expected%5 == 1 {
		expected++
	}
	if expected != functionalTasks {
		return fmt.Errorf("result count/order ended at %d, want %d", expected, functionalTasks)
	}
	return nil
}

func candidateWaitAllocations() uint64 {
	p := pool.NewWithResults[payload]().WithMaxGoroutines(1)
	for index := 0; index < metricTasks; index++ {
		index := index
		p.Go(func() payload { return payload{ID: index} })
	}
	release := make(chan struct{})
	accepted := make(chan struct{})
	go func() {
		p.Go(func() payload {
			<-release
			return payload{ID: metricTasks}
		})
		close(accepted)
	}()
	<-accepted
	return allocatedBytes(func() {
		close(release)
		payloadSink = p.Wait()
	})
}

func allocatedBytes(function func()) uint64 {
	runtime.GC()
	var before runtime.MemStats
	var after runtime.MemStats
	runtime.ReadMemStats(&before)
	function()
	runtime.ReadMemStats(&after)
	return after.TotalAlloc - before.TotalAlloc
}

func init() {
	runtime.GOMAXPROCS(2)
}
