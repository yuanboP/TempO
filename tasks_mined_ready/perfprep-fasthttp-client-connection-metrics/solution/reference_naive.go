// perfprep-destination: perfprep_reference.go
package fasthttp

// ConnsCount returns total connection count across all HostClients managed by Client.
func (c *Client) ConnsCount() int {
	c.mLock.RLock()
	defer c.mLock.RUnlock()

	n := 0
	add := func(v *HostClient) {
		v.connsLock.Lock()
		defer v.connsLock.Unlock()
		n += v.connsCount - len(v.conns)
		for range v.conns {
			n++
		}
	}
	for _, v := range c.m {
		add(v)
	}
	for _, v := range c.ms {
		add(v)
	}
	return n
}

// IdleConnsCount returns total idle connection count across all HostClients managed by Client.
func (c *Client) IdleConnsCount() int {
	c.mLock.RLock()
	defer c.mLock.RUnlock()

	n := 0
	add := func(v *HostClient) {
		v.connsLock.Lock()
		defer v.connsLock.Unlock()
		for range v.conns {
			n++
		}
	}
	for _, v := range c.m {
		add(v)
	}
	for _, v := range c.ms {
		add(v)
	}
	return n
}
