Extend `Phoenix.Router.pipe_through/1` so one list can freely combine all of the forms developers use for route pipelines:

- a named router pipeline;
- a local function plug;
- a local function plug with options as `{plug, opts}`;
- a module plug;
- a module plug with options as `{plug, opts}`.

The entries must execute in declaration order, receive their supplied options, and retain normal Plug halting behavior. Existing single-form and multiple-`pipe_through/1` usage must remain compatible. Update the public documentation and focused router pipeline tests to describe and cover the complete accepted set.

Work only in the provided repository. The test environment is offline, so do not add dependencies or require external services.
