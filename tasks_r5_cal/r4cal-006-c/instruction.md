Implement the API-key identity response for `GET /api/auth`.

When authentication succeeds with an API key, return HTTP 200 with JSON in this shape:

```json
{
  "key": {
    "name": "the-key-name",
    "owner": {
      "type": "user",
      "name": "the-owner-name"
    }
  }
}
```

For a user-owned key, `owner.type` is `"user"` and `owner.name` is the user's username. For an organization-owned key, `owner.type` is `"organization"` and `owner.name` is the organization's name.

Keep successful authentication behavior for non-key credentials unchanged, and preserve all existing authorization and error behavior.
