Add opt-in remembered authentication to the SEA user API in this historical Gun checkout.

Required public behavior:

- Preserve `gun.user().create(alias, password[, options][, callback])` and `gun.user().auth(alias, password[, options][, callback])`.
- Add `gun.user().leave([options][, callback])` and `gun.user().recall([ttlSeconds][, callback])`.
- Every method above must invoke the optional callback and also return a Promise.
- `auth(alias, password, {pin})` must store a signed, encrypted remembered credential. After a page reload or a full browser restart, `await user.recall(60)` followed by `await user.auth(alias, undefined, {pin})` must restore the login.
- `{session: true}` makes the remembered credential session-only: it may survive a page reload, but not a full browser restart.
- `{ttl: seconds}` sets the saved credential lifetime. `recall(ttlSeconds)` must also reject credentials older than the requested recall window.
- A wrong PIN, an expired record, or any modification to the persisted record must reject authentication without activating `user.is`.
- `leave()` must clear active private material and session storage. It may retain the encrypted opt-in remember record for a later recall. `leave({forget: true})` must additionally erase the persistent remember record.
- The implementation must work with `crypto.subtle` and with Safari's `crypto.webkitSubtle` fallback.

Keep these existing SEA operations public and asynchronous, with both callback and Promise use:

- `Gun.SEA.proof(password, salt[, callback])`
- `Gun.SEA.pair([callback])`, resolving to an object containing `pub` and `priv`
- `Gun.SEA.sign(value, privateKey[, callback])`
- `Gun.SEA.verify(value, publicKey, signature[, callback])`
- `Gun.SEA.enc(value, key[, callback])` and `Gun.SEA.dec(ciphertext, key[, callback])`
- Preserve `Gun.SEA.en` and `Gun.SEA.de` as aliases for `enc` and `dec`.

Do not require a network connection at runtime.
