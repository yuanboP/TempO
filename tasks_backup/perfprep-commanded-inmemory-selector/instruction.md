# Honor selectors in the InMemory event store

Update `Commanded.EventStore.Adapters.InMemory` so persistent subscriptions honor the existing `:selector` subscription option.

The selector is a one-argument function that receives each `Commanded.EventStore.RecordedEvent`. Deliver only events for which it returns a truthy value. This must work for subscriptions to an individual stream and to `:all`, for events already stored when the subscription starts and for events appended later. Events excluded by the selector must not prevent later matching events from being delivered or acknowledged normally.

Subscriptions without a selector must retain their current behavior.
