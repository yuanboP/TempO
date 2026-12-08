Update the `FusionHybridCache` adapter so that calling `RemoveByTagAsync("*")` clears all entries. Calls with any other tag must keep their existing behavior.
