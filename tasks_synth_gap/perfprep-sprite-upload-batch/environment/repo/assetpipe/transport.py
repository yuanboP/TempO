"""Transfers to a remote store."""


class TransferError(Exception):
    pass


class Transfer:
    def __init__(self, remote):
        self._channel = remote.connect()
        self._closed = False

    def put(self, key, data):
        if self._closed:
            raise TransferError("transfer is closed")
        self._channel.write(key, data)

    def close(self):
        if not self._closed:
            self._channel.release()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_tb):
        self.close()
        return False
