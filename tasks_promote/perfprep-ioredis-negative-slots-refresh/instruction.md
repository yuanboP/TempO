Update Redis Cluster behavior so that setting `slotsRefreshInterval` to a negative number disables automatic periodic cluster slot refreshes. Non-negative values must retain the existing behavior.
