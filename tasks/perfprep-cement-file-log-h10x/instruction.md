Add optional file output for Cement framework logging in `/app/cement`.

When `CEMENT_FRAMEWORK_LOG_FILE` names a path, `MinimalLogger` must send framework log records to that file as well as to the existing console output. The existing `CEMENT_LOG` and debug switches must remain responsible for enabling framework logging. Leave behavior unchanged when `CEMENT_FRAMEWORK_LOG_FILE` is unset, and do not add any runtime dependencies.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
