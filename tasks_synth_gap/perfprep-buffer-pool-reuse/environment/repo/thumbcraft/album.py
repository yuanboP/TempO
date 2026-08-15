"""Album loading and ordering."""

import os

from . import codec


class Album:
    """An ordered collection of images."""

    def __init__(self, title, images=()):
        self.title = title
        self._images = list(images)

    def add(self, image):
        self._images.append(image)

    def __iter__(self):
        return iter(self._images)

    def __len__(self):
        return len(self._images)


def from_dir(path):
    album = Album(os.path.basename(os.path.normpath(path)))
    for name in sorted(os.listdir(path)):
        if name.endswith(".pgm"):
            with open(os.path.join(path, name), "rb") as fh:
                album.add(codec.decode(fh.read()))
    return album
