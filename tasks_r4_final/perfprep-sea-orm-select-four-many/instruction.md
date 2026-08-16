Add consolidated execution for four-model star-topology selects.

Provide `SelectFour::consolidate()` and a corresponding public selector type. For a star topology (`E -> F`, `E -> G`, and `E -> H`), calling `.consolidate().all(db)` must return:

`Vec<(E::Model, Vec<F::Model>, Vec<G::Model>, Vec<H::Model>)>`

Group joined rows by the first model, preserve the first models' query order, remove duplicate child models introduced by join cross-products, and return empty child vectors when a relation is absent. Only the star topology needs an `.all()` implementation. Keep the API consistent with the existing two- and three-model consolidation APIs.
