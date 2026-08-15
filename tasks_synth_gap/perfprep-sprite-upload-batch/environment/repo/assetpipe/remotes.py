"""Remote store backends."""

import os


class MemoryRemote:
    def __init__(self):
        self.objects = {}

    def connect(self):
        return _MemoryChannel(self.objects)


class _MemoryChannel:
    def __init__(self, objects):
        self._objects = objects

    def write(self, key, data):
        self._objects[key] = bytes(data)

    def release(self):
        pass


class DirectoryRemote:
    def __init__(self, root):
        self.root = root

    def connect(self):
        return _DirectoryChannel(self.root)


class _DirectoryChannel:
    def __init__(self, root):
        self._root = root

    def write(self, key, data):
        path = os.path.join(self._root, *key.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)

    def release(self):
        pass
