Add Arrow IPC stream reader and writer support for delta dictionary batches.

Expose `DictionaryHandling::Delta` from `arrow_ipc::writer` and allow selecting it with `IpcWriteOptions::with_dictionary_handling`. A stream written with this option must remain readable by `StreamReader` as dictionaries grow across record batches, including batches that reuse prior values and add new values. Existing default dictionary behavior must remain compatible.

Provide public `finish_preserve_values` methods on the string, binary, fixed-size binary, and primitive dictionary builders for constructing successive dictionary batches.
