"""Client and in-process backend for the user directory."""

import json

from .models import Profile


class DirectoryService:
    """Answers encoded directory requests from a client."""

    def __init__(self, records):
        self._records = {record["user_id"]: dict(record) for record in records}

    def handle(self, raw):
        """Serve one encoded request."""
        request = json.loads(raw)
        op = request["op"]
        if op == "lookup":
            body = self._records[request["user_id"]]
        elif op == "roster":
            body = [self._records[user_id] for user_id in request["user_ids"]]
        else:
            raise ValueError("unknown op: " + op)
        return json.dumps(body)


class DirectoryClient:
    """Client for the user directory."""

    def __init__(self, service):
        self._service = service

    def _request(self, op, **params):
        payload = dict(params)
        payload["op"] = op
        return json.loads(self._service.handle(json.dumps(payload)))

    def lookup(self, user_id):
        """Fetch one member's profile."""
        record = self._request("lookup", user_id=user_id)
        return Profile(**record)

    def roster(self, user_ids):
        """Fetch profiles for a group of members."""
        records = self._request("roster", user_ids=sorted(user_ids))
        return {record["user_id"]: Profile(**record) for record in records}
